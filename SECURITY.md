# Security Policy & Threat Model

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `2.0.x` (`main`) | Yes |
| `< 2.0.0` | Security fixes via upgrade to `2.0.x` |

## Local Execution & Privacy Threat Model

1. **Zero Outbound Network Enforcement (CSP):**
   - `index.html` embeds `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:;">` and contains zero external scripts, stylesheets, fonts, or network calls (`fetch`, `XMLHttpRequest`, `WebSocket`).
   - Dropped or opened `.jsonl` files are parsed strictly inside browser memory via `FileReader`.
2. **XSS & Prototype-Pollution Hardening:**
   - All user/trace fields rendered into HTML pass through `escapeHtml()` (`&`, `<`, `>`, `"`, `'`), and `index.html` enforces `script-src` without external origins.
   - Parsed JSON objects are cloned through null-safe plain key iteration filtering `constructor`, `prototype`, and dunder prototype keys (`Object.assign` is prohibited).
3. **`#trace=` Share Links & Browser History Boundary:**
   - URL `#trace=<base64>` fragments are **Base64-encoded, NOT encrypted**. Although URL fragments (`#...`) are not transmitted in HTTP requests to servers, they **are** recorded in local browser history, visible over shoulder/screen shares, and readable by anyone with whom you share the URL.
   - Therefore, Chronos **never** writes trace data into `window.location.hash` or the clipboard automatically. Sharing requires opening the **Informed Consent Share Dialog**, leaves **automatic secret redaction enabled by default**, and provides a one-click **Clear `#trace` From URL** action.
   - For sensitive production incidents, prefer **🧹 Export Sanitized** (`.sanitized.jsonl`) over URL links.

## Reporting a Vulnerability

Please report security vulnerabilities privately through GitHub Private Vulnerability Reporting:

- **GitHub Security Advisories:** https://github.com/aoxendine3/chronos-debugger/security/advisories/new

Do not open public issues containing live credentials or exploit payloads.
