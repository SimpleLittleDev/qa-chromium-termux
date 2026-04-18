# QA Checklist

Use this checklist for full QA passes. Keep the final report focused on defects and verified behavior, not on narrating every checkbox.

## Product Flow

- Verify the first-run path, returning-user path, signed-out path, and error-recovery path.
- Verify every primary CTA reaches the expected next state.
- Verify empty, loading, partial-data, success, validation-error, and server-error states.
- Verify destructive actions require clear confirmation and cannot be triggered accidentally.
- Verify copy is specific, user-facing, and consistent with the action being performed.

## Frontend Behavior

- Test mobile narrow, mobile tall, tablet, laptop, and wide desktop widths.
- Verify text fits without clipping, overlap, layout shift, or hidden controls.
- Verify keyboard focus order, visible focus states, escape behavior for dialogs, and tab trapping where required.
- Verify hover, active, disabled, loading, and error states for interactive elements.
- Verify images have useful dimensions, alt behavior, lazy loading where appropriate, and no broken same-origin assets.
- Verify Android touch behavior: tap targets, long labels, scroll inertia, pull-to-refresh risk, virtual-keyboard resizing, sticky controls, safe-area spacing, and back-button behavior.
- Verify orientation changes when the product is likely to be used on phones or tablets.

## Forms

- Submit valid input and confirm the success state.
- Submit required fields empty.
- Submit overlong values, special characters, HTML/script-like text, Unicode, duplicate values, and malformed email/URL values.
- Confirm client validation and server validation agree.
- Confirm mutation routes reject unauthenticated, unauthorized, malformed, and CSRF-risk requests.

## API And Data

- Verify each route returns the expected status code for success, validation error, unauthorized, forbidden, not found, conflict, rate limit, and server error cases.
- Confirm database writes are transactional where partial writes would corrupt state.
- Confirm list endpoints paginate, filter, sort, and bound payload sizes.
- Confirm user-scoped data cannot be read or changed across accounts.
- Confirm errors avoid leaking secrets, SQL, stack traces, tokens, or internal IDs unless intentionally public.

## Security Smoke Tests

- Check output encoding by entering `<script>alert(1)</script>`, event-handler payloads, template syntax, and URL payloads in user-controlled fields.
- Check SQL/ORM injection posture by reviewing parameterized queries and trying common quote/comment payloads against search and filter inputs.
- Check CSRF posture for cookie-authenticated mutations.
- Check cookies for `HttpOnly`, `Secure` on HTTPS, and `SameSite`.
- Check CSP, frame protection, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, and HTTPS HSTS where applicable.
- Check CORS rules for overly broad origins and credentialed wildcard combinations.
- Check that production error pages avoid stack traces, source maps, environment variables, tokens, and internal service names.

## Performance Smoke Tests

- Use production build output for final performance checks.
- Confirm compressed static assets, cache headers, and hashed filenames for immutable assets.
- Check HTML size, critical CSS/JS volume, large images, blocking third-party scripts, and duplicate bundles.
- Verify route transitions remain responsive on a mid-range Android device.
- Verify expensive work is debounced, paginated, streamed, cached, or moved off the critical render path.
- Use `probe` asset output as a smoke signal, then inspect build analyzer or framework output if the critical payload looks oversized.

## Termux Evidence

- Run `doctor` once per environment and mention browser/headless capability in the report.
- Run `probe` on the homepage and any changed or high-risk routes.
- Use `--strict` only when warnings should fail the check; otherwise treat warnings as triage prompts.
- Use `open` for visible manual verification and include the device/browser used.
- Capture screenshots or DOM dumps only when Chromium CLI is available; otherwise report the environment limitation.

## Report Format

- Severity: blocker, high, medium, low.
- Evidence: route, viewport, account state, input, command, screenshot/DOM path if available.
- Reproduction: exact steps from a clean state.
- Expected: concrete expected behavior.
- Actual: concrete observed behavior.
- Verification: command or manual pass used after the fix.
