#!/usr/bin/env python3
"""Termux-friendly web QA helper that avoids Playwright."""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from http.cookies import SimpleCookie


BROWSER_BINS = (
    "chromium",
    "chromium-browser",
    "google-chrome",
    "google-chrome-stable",
    "chrome",
)

SECURITY_HEADERS = (
    "content-security-policy",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
)

VIEWPORTS = (
    ("mobile-narrow", 390, 844),
    ("mobile-large", 430, 932),
    ("tablet", 768, 1024),
    ("laptop", 1366, 768),
    ("desktop-wide", 1440, 900),
)

ARTIFACT_ROOT = os.path.join(
    os.environ.get("QA_CHROMIUM_TERMUX_TMP", os.path.join(os.path.expanduser("~"), "tmp")),
    "qa-chromium-termux",
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self.html_lang = False
        self.charset = False
        self.meta_viewport = False
        self.meta_description = False
        self.canonical = False
        self.manifest = False
        self.assets: list[str] = []
        self.forms: list[dict[str, str]] = []
        self.inline_scripts = 0
        self.external_scripts = 0
        self.images_without_alt = 0
        self.inputs: list[dict[str, str]] = []
        self.required_inputs = 0
        self.password_inputs_without_autocomplete = 0
        self.buttons_without_type = 0
        self.ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {k.lower(): v or "" for k, v in attrs}
        tag = tag.lower()
        element_id = data.get("id")
        if element_id:
            self.ids.append(element_id)
        if tag == "html":
            self.html_lang = bool(data.get("lang", "").strip())
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = data.get("name", "").lower()
            http_equiv = data.get("http-equiv", "").lower()
            content = data.get("content", "")
            if name == "viewport":
                self.meta_viewport = True
            if name == "description" and content.strip():
                self.meta_description = True
            if data.get("charset") or (
                http_equiv == "content-type" and "charset=" in content.lower()
            ):
                self.charset = True
        elif tag == "script":
            src = data.get("src")
            if src:
                self.external_scripts += 1
                self.assets.append(src)
            else:
                self.inline_scripts += 1
        elif tag == "link" and data.get("href") and data.get("rel"):
            rel = {part for part in re.split(r"\s+", data["rel"].lower()) if part}
            if "canonical" in rel:
                self.canonical = True
            if "manifest" in rel:
                self.manifest = True
            if rel.intersection({"stylesheet", "preload", "modulepreload"}):
                self.assets.append(data["href"])
        elif tag == "img":
            src = data.get("src")
            if src:
                self.assets.append(src)
            if not data.get("alt"):
                self.images_without_alt += 1
        elif tag == "form":
            self.forms.append(
                {
                    "method": data.get("method", "get").lower(),
                    "action": data.get("action", ""),
                }
            )
        elif tag == "button":
            if not data.get("type"):
                self.buttons_without_type += 1
        elif tag in {"input", "textarea", "select"}:
            input_type = data.get("type", "text" if tag == "input" else tag).lower()
            required = "required" in data
            self.inputs.append(
                {
                    "type": input_type,
                    "name": data.get("name", ""),
                    "required": required,
                    "autocomplete": data.get("autocomplete", ""),
                }
            )
            if required:
                self.required_inputs += 1
            if input_type == "password" and not data.get("autocomplete"):
                self.password_inputs_without_autocomplete += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data.strip()

    def duplicate_ids(self) -> list[str]:
        seen: set[str] = set()
        duplicates: list[str] = []
        for element_id in self.ids:
            if element_id in seen and element_id not in duplicates:
                duplicates.append(element_id)
            seen.add(element_id)
        return duplicates


def which(name: str) -> str | None:
    return shutil.which(name)


def chromium_binary() -> str | None:
    for name in BROWSER_BINS:
        path = which(name)
        if path:
            return path
    return None


def validate_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise SystemExit(f"Expected an http(s) URL, got: {url}")


def print_kv(key: str, value: object) -> None:
    print(f"- {key}: {value}")


def command_status(name: str) -> str:
    path = which(name)
    return path if path else "missing"


def doctor(_: argparse.Namespace) -> int:
    print("# Chromium Termux QA Doctor")
    print_kv("termux-open-url", command_status("termux-open-url"))
    print_kv("am", command_status("am"))
    print_kv("curl", command_status("curl"))
    print_kv("python", sys.executable)
    print_kv("chromium-cli", chromium_binary() or "missing")
    print_kv("artifact_root", ARTIFACT_ROOT)
    print_kv("DISPLAY", os.environ.get("DISPLAY", "unset"))
    print_kv("TERMUX_VERSION", os.environ.get("TERMUX_VERSION", "unset"))
    print()
    if which("termux-open-url"):
        print("Visible browser launch: available via termux-open-url.")
    elif which("am"):
        print("Visible browser launch: available via Android Activity Manager fallback.")
    else:
        print("Visible browser launch: missing; install Termux:API or open URLs manually.")
    if chromium_binary():
        print("Headless DOM/screenshot: may work if the Chromium build supports headless mode.")
    else:
        print("Headless DOM/screenshot: unavailable without a Chromium CLI binary.")
    return 0


def viewports(_: argparse.Namespace) -> int:
    print("# Recommended Viewports")
    for name, width, height in VIEWPORTS:
        print(f"- {name}: {width}x{height}")
    return 0


def open_url(args: argparse.Namespace) -> int:
    validate_url(args.url)
    if args.package and which("am"):
        cmd = [
            "am",
            "start",
            "-a",
            "android.intent.action.VIEW",
            "-d",
            args.url,
            args.package,
        ]
        return subprocess.call(cmd)
    if which("termux-open-url"):
        return subprocess.call(["termux-open-url", args.url])
    if which("am"):
        return subprocess.call(
            ["am", "start", "-a", "android.intent.action.VIEW", "-d", args.url]
        )
    browser = chromium_binary()
    if browser:
        subprocess.Popen([browser, args.url])
        print(f"Opened with {browser}")
        return 0
    print("No browser launcher found. Open this URL manually:")
    print(args.url)
    return 1


def fetch(url: str, timeout: float) -> tuple[int, dict[str, str], bytes, float, str]:
    headers = {
        "User-Agent": "Codex-Termux-QA/1.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    request = urllib.request.Request(url, headers=headers)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            elapsed_ms = (time.perf_counter() - start) * 1000
            final_url = response.geturl()
            return response.status, dict(response.headers.items()), body, elapsed_ms, final_url
    except urllib.error.HTTPError as exc:
        body = exc.read()
        elapsed_ms = (time.perf_counter() - start) * 1000
        return exc.code, dict(exc.headers.items()), body, elapsed_ms, exc.geturl()


def lower_headers(headers: dict[str, str]) -> dict[str, str]:
    return {k.lower(): v for k, v in headers.items()}


def same_origin_assets(base_url: str, assets: list[str], limit: int) -> list[str]:
    parsed_base = urllib.parse.urlparse(base_url)
    result: list[str] = []
    seen: set[str] = set()
    for raw in assets:
        if raw.startswith("data:") or raw.startswith("blob:") or raw.startswith("#"):
            continue
        resolved = urllib.parse.urljoin(base_url, html.unescape(raw))
        parsed = urllib.parse.urlparse(resolved)
        if (parsed.scheme, parsed.netloc) != (parsed_base.scheme, parsed_base.netloc):
            continue
        if resolved not in seen:
            result.append(resolved)
            seen.add(resolved)
        if len(result) >= limit:
            break
    return result


def insecure_assets(base_url: str, assets: list[str], limit: int = 10) -> list[str]:
    parsed_base = urllib.parse.urlparse(base_url)
    if parsed_base.scheme != "https":
        return []
    result: list[str] = []
    seen: set[str] = set()
    for raw in assets:
        if raw.startswith("data:") or raw.startswith("blob:") or raw.startswith("#"):
            continue
        resolved = urllib.parse.urljoin(base_url, html.unescape(raw))
        if urllib.parse.urlparse(resolved).scheme == "http" and resolved not in seen:
            result.append(resolved)
            seen.add(resolved)
        if len(result) >= limit:
            break
    return result


def cookie_findings(headers: dict[str, str], https: bool) -> list[str]:
    raw_values = []
    for key, value in headers.items():
        if key.lower() == "set-cookie":
            raw_values.append(value)
    findings: list[str] = []
    for raw in raw_values:
        cookie = SimpleCookie()
        try:
            cookie.load(raw)
        except Exception:
            findings.append("Set-Cookie header could not be parsed")
            continue
        for morsel in cookie.values():
            flags = raw.lower()
            name = morsel.key
            if "httponly" not in flags:
                findings.append(f"Cookie `{name}` missing HttpOnly")
            if https and "secure" not in flags:
                findings.append(f"Cookie `{name}` missing Secure on HTTPS")
            if "samesite" not in flags:
                findings.append(f"Cookie `{name}` missing SameSite")
    return findings


def probe(args: argparse.Namespace) -> int:
    validate_url(args.url)
    status, headers, body, elapsed_ms, final_url = fetch(args.url, args.timeout)
    lh = lower_headers(headers)
    content_type = lh.get("content-type", "")
    text = body.decode("utf-8", errors="replace")
    parser = PageParser()
    is_html = (
        "html" in content_type
        or text.lstrip().startswith("<!DOCTYPE")
        or "<html" in text[:500].lower()
    )
    if is_html:
        parser.feed(text)
    duplicate_ids = parser.duplicate_ids()
    final_scheme = urllib.parse.urlparse(final_url).scheme
    csp = lh.get("content-security-policy", "").lower()
    frame_protection = "frame-ancestors" in csp or "x-frame-options" in lh
    warning_notes: list[str] = []

    print("# Web QA Probe")
    print_kv("url", args.url)
    print_kv("final_url", final_url)
    print_kv("status", status)
    print_kv("elapsed_ms", f"{elapsed_ms:.1f}")
    print_kv("content_type", content_type or "missing")
    print_kv("cache_control", lh.get("cache-control", "missing"))
    print_kv("content_encoding", lh.get("content-encoding", "missing"))
    print_kv("body_bytes", len(body))
    print_kv("title", parser.title or "missing")
    print_kv("html_lang", parser.html_lang)
    print_kv("charset", parser.charset)
    print_kv("meta_viewport", parser.meta_viewport)
    print_kv("meta_description", parser.meta_description)
    print_kv("canonical", parser.canonical)
    print_kv("manifest", parser.manifest)
    print_kv("external_scripts", parser.external_scripts)
    print_kv("inline_scripts", parser.inline_scripts)
    print_kv("forms", len(parser.forms))
    print_kv("inputs", len(parser.inputs))
    print_kv("required_inputs", parser.required_inputs)
    print_kv(
        "password_inputs_without_autocomplete",
        parser.password_inputs_without_autocomplete,
    )
    print_kv("buttons_without_type", parser.buttons_without_type)
    print_kv("images_without_alt", parser.images_without_alt)
    print_kv("duplicate_ids", len(duplicate_ids))
    print()

    print("## Security Headers")
    for header in SECURITY_HEADERS:
        print_kv(header, "present" if header in lh else "missing")
    print_kv("frame_protection", "present" if frame_protection else "missing")
    if final_scheme == "https":
        print_kv("strict-transport-security", "present" if "strict-transport-security" in lh else "missing")

    cookie_notes = cookie_findings(headers, final_scheme == "https")
    if cookie_notes:
        print()
        print("## Cookie Findings")
        for note in cookie_notes:
            print(f"- {note}")

    assets = same_origin_assets(final_url, parser.assets, args.asset_limit)
    if assets:
        print()
        print("## Same-Origin Asset Probe")
        for asset_url in assets:
            try:
                asset_status, asset_headers, asset_body, asset_ms, _ = fetch(asset_url, args.timeout)
                asset_lh = lower_headers(asset_headers)
                cache = asset_lh.get("cache-control", "missing")
                asset_type = asset_lh.get("content-type", "missing")
                print(
                    f"- {asset_status} {asset_ms:.1f}ms {len(asset_body)} bytes "
                    f"type={asset_type} cache={cache} {asset_url}"
                )
            except Exception as exc:
                print(f"- ERROR {asset_url}: {exc}")

    print()
    print("## Heuristic Notes")
    if status >= 500:
        warning_notes.append("Server returned a 5xx status; treat as a blocking defect.")
    if status in {401, 403}:
        warning_notes.append("Route is auth-protected; verify expected auth boundary.")
    if status == 404:
        warning_notes.append("Route returned 404; verify the route is expected to exist.")
    if is_html:
        if not parser.title:
            warning_notes.append("Missing document title can hurt accessibility and navigation.")
        if not parser.html_lang:
            warning_notes.append("Missing `<html lang>` can hurt screen reader pronunciation.")
        if not parser.charset:
            warning_notes.append("Missing charset declaration can cause text encoding issues.")
        if not parser.meta_viewport:
            warning_notes.append("Missing viewport meta tag can break mobile layout.")
        if parser.inline_scripts:
            warning_notes.append("Inline scripts exist; verify CSP and XSS posture.")
        if parser.images_without_alt:
            warning_notes.append("Images without alt text exist; verify accessibility intent.")
        if parser.password_inputs_without_autocomplete:
            warning_notes.append("Password inputs without autocomplete can degrade password-manager UX.")
        if parser.buttons_without_type:
            warning_notes.append("Buttons without explicit type can submit forms unexpectedly.")
        if duplicate_ids:
            sample = ", ".join(duplicate_ids[:5])
            warning_notes.append(f"Duplicate element IDs found: {sample}")
    else:
        warning_notes.append("Non-HTML response; verify API status, schema, and body separately.")
    if not any(h in lh for h in SECURITY_HEADERS):
        warning_notes.append("No modern security headers detected.")
    if not frame_protection:
        warning_notes.append("No CSP frame-ancestors or X-Frame-Options detected.")
    if final_scheme == "https" and "strict-transport-security" not in lh:
        warning_notes.append("HTTPS response is missing Strict-Transport-Security.")
    for asset_url in insecure_assets(final_url, parser.assets):
        warning_notes.append(f"HTTPS page references insecure asset: {asset_url}")

    if warning_notes:
        for note in warning_notes:
            print(f"- {note}")
    else:
        print("- No heuristic warnings detected.")

    if status >= 500:
        return 2
    if args.strict and warning_notes:
        return 1
    return 0


def chromium_command(url: str, extra: list[str]) -> list[str]:
    browser = chromium_binary()
    if not browser:
        raise SystemExit("No Chromium CLI binary found.")
    return [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        *extra,
        url,
    ]


def safe_url_slug(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    raw = f"{parsed.netloc}{parsed.path or '/'}".strip("/")
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-")
    return slug[:80] or "page"


def default_artifact_path(kind: str, extension: str, url: str, suffix: str = "") -> str:
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    parts = [safe_url_slug(url)]
    if suffix:
        parts.append(suffix)
    parts.append(timestamp)
    directory = os.path.join(ARTIFACT_ROOT, kind)
    os.makedirs(directory, exist_ok=True)
    return os.path.join(directory, "-".join(parts) + extension)


def ensure_parent_dir(path: str) -> None:
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)


def run_chromium_with_legacy_retry(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    first = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if first.returncode == 0:
        return first
    legacy = ["--headless" if item == "--headless=new" else item for item in cmd]
    return subprocess.run(legacy, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def dump_dom(args: argparse.Namespace) -> int:
    validate_url(args.url)
    result = run_chromium_with_legacy_retry(chromium_command(args.url, ["--dump-dom"]))
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        return result.returncode
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(result.stdout)
        print(args.out)
    else:
        print(result.stdout)
    return 0


def screenshot(args: argparse.Namespace) -> int:
    validate_url(args.url)
    out = os.path.abspath(
        args.out
        or default_artifact_path(
            "screenshots",
            ".png",
            args.url,
            f"{args.width}x{args.height}",
        )
    )
    ensure_parent_dir(out)
    size = f"{args.width},{args.height}"
    result = run_chromium_with_legacy_retry(
        chromium_command(args.url, [f"--screenshot={out}", f"--window-size={size}"])
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        return result.returncode
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        sys.stderr.write(f"Chromium exited successfully but did not create a screenshot at {out}\n")
        if result.stderr:
            sys.stderr.write(result.stderr)
        return 1
    print(out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Termux Chromium QA helper")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor_parser = sub.add_parser("doctor", help="check Termux browser tooling")
    doctor_parser.set_defaults(func=doctor)

    viewports_parser = sub.add_parser("viewports", help="print recommended responsive QA sizes")
    viewports_parser.set_defaults(func=viewports)

    open_parser = sub.add_parser("open", help="open a URL in Chromium/Android browser")
    open_parser.add_argument("url")
    open_parser.add_argument("--package", help="optional Android browser package name")
    open_parser.set_defaults(func=open_url)

    probe_parser = sub.add_parser("probe", help="probe HTTP, HTML, assets, cookies, and security headers")
    probe_parser.add_argument("url")
    probe_parser.add_argument("--timeout", type=float, default=10.0)
    probe_parser.add_argument("--asset-limit", type=int, default=12)
    probe_parser.add_argument(
        "--strict",
        action="store_true",
        help="exit nonzero when heuristic warnings are detected",
    )
    probe_parser.set_defaults(func=probe)

    dom_parser = sub.add_parser("dump-dom", help="dump DOM using a local Chromium CLI binary")
    dom_parser.add_argument("url")
    dom_parser.add_argument("--out")
    dom_parser.set_defaults(func=dump_dom)

    shot_parser = sub.add_parser("screenshot", help="capture a screenshot using a local Chromium CLI binary")
    shot_parser.add_argument("url")
    shot_parser.add_argument(
        "--out",
        help="output PNG path; defaults to $HOME/tmp/qa-chromium-termux/screenshots",
    )
    shot_parser.add_argument("--width", type=int, default=390)
    shot_parser.add_argument("--height", type=int, default=844)
    shot_parser.set_defaults(func=screenshot)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
