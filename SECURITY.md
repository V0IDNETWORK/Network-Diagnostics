# Security Policy

## Scope

Network-Diagnostics is a low-impact connectivity utility. It is not a vulnerability scanner or penetration-testing framework.

## Reporting a vulnerability

Do not disclose credentials, private endpoint details, IP addresses, or exploit payloads in public issues. Report suspected security problems privately through the repository's configured GitHub security reporting channel. Include the affected version, impact, reproduction conditions, and a minimal safe proof of concept.

## Security controls

- Explicit consent is required before public IP lookup and endpoint diagnostics.
- Public-IP lookup metadata is excluded from all exported reports.
- URL credentials and common secret-bearing query parameters are rejected.
- Private, loopback, link-local, multicast, unspecified, and reserved destinations are blocked by default.
- Private-target allowance is limited to custom URLs and requires an explicit command-line option.
- DNS results are validated and used for direct address-pinned TCP and HTTP(S) connections.
- TLS certificate and hostname verification remain enabled.
- HTTP bodies are read only within a small configured bound.
- Concurrency, endpoint samples, and timeouts are bounded.
- Local command execution uses argument arrays and does not invoke a shell.
- Flutter project checks disable pub resolution; Gradle project checks use offline mode.
- Flutter Doctor is opt-in and disclosed as potentially network-active.
- Reports are local-only and are never transmitted automatically.

## Safe-use boundaries

Only test public endpoints or custom destinations that you own or are authorized to assess. Do not use the tool to enumerate private networks, scan port ranges, bypass network restrictions, or overload services.
