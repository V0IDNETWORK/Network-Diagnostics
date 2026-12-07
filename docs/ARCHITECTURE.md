# Architecture

## System boundaries

Network-Diagnostics is divided into four execution domains:

1. Consent and optional public-IP display
2. Public endpoint transport diagnostics
3. Local development-toolchain inventory and opt-in project validation
4. Local report serialization

These domains share data models but do not share public-IP lookup data with the report writer.

## Runtime sequence

```text
CLI argument parsing
    |
    v
Catalog loading and structural validation
    |
    v
Optional public-IP consent ---- decline ----> exit without lookup
    |
    v
Optional GeoIP display
    |
    v
Continuation confirmation
    |
    v
Network diagnostics consent ---- decline ----> exit without endpoint requests
    |
    +-----------------------------+
    |                             |
    v                             v
Local environment audit           Endpoint worker pool
    |                             |
    |                             +--> URL validation
    |                             +--> DNS resolution and address policy
    |                             +--> TCP connection
    |                             +--> TLS verification
    |                             +--> bounded HTTP transaction
    |                             +--> result classification
    |                             |
    +--------------+--------------+
                   |
                   v
        JSON and CSV serialization
```

The local environment audit is not a substitute for endpoint testing. It inspects available tools, Android SDK layout, project markers, ADB device inventory, and optional project tasks. Project commands are executed only when explicitly selected.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `src/cli.py` | CLI contract, category selection, consent orchestration, bounded worker pool, progress output |
| `src/catalog.py` | Catalog loading, schema checks, duplicate suppression, URL validation |
| `src/consent.py` | Explicit opt-in prompts and consent disclosures |
| `src/ip_info.py` | Optional display-only public IP lookup |
| `src/safety.py` | URL validation, sensitive query filtering, DNS address policy |
| `src/dns_checker.py` | Resolver timing and address resolution |
| `src/tcp_checker.py` | Direct TCP connection measurement |
| `src/tls_checker.py` | TLS handshake and peer certificate details |
| `src/https_checker.py` | Address-pinned HTTP(S), request fallback, bounded body reads |
| `src/diagnostics.py` | Per-endpoint orchestration, sampling, rate limiting, final interpretation |
| `src/environment.py` | Local IDE/SDK/tool detection, Android SDK inventory, project discovery and opt-in local checks |
| `src/models.py` | Endpoint and result dataclasses |
| `src/reporter.py` | JSON/CSV output and field allowlisting |
| `config/endpoints.json` | Independent, editable public endpoint catalog |

## Network execution model

### URL and DNS policy

Custom and catalog URLs must use HTTP or HTTPS. Embedded URL credentials and common secret-bearing query parameter names are rejected. The operating-system resolver supplies address records. Non-global, loopback, private, link-local, multicast, unspecified, and reserved addresses are rejected by default. `--allow-private` is restricted to custom endpoint entries and does not permit multicast or reserved targets.

### Address pinning

The TCP and HTTP(S) implementations use the resolver-approved address list. HTTP requests do not perform a second uncontrolled hostname lookup. HTTPS retains the original hostname as the TLS Server Name Indication value and validates the certificate hostname against it.

### Request bounds

The worker pool has a bounded maximum size. Each socket operation has a timeout. Per-host pacing reduces bursts against a single service. Each endpoint uses one to three samples. HTTP starts with `HEAD`; only `405` and `501` trigger the ranged `GET` fallback, whose response read is capped at 1 KiB.

### Interpretation

A complete HTTP response demonstrates that an HTTP server was reached even when the status is 401, 403, 404, 429, or another application response. Transport, TLS, DNS, access-control, and application outcomes remain distinct in the result model.

## Local toolchain model

`src/environment.py` resolves command paths without a shell and records bounded version-probe output. Android SDK inventory is derived from explicit SDK environment variables and standard platform paths. It checks directory presence and package-folder names without installing or modifying components.

ADB device enumeration is a local command. Project discovery looks for `pubspec.yaml`, Gradle settings/build files, a Gradle wrapper, Android manifest files, and common Flutter test directories.

When enabled, Flutter project validation uses `flutter analyze --no-pub` and `flutter test --no-pub`. Android projects with an application manifest use the project wrapper with `testDebugUnitTest --offline`; generic Gradle projects use `test --offline`. These commands intentionally avoid dependency retrieval, but they execute project-controlled build scripts and tests. Run them only for trusted source trees. Flutter Doctor is a separate option because it may perform network checks and is disclosed in Stage B consent.

The audit does not start Android Studio, create an emulator, install software, change PATH, accept Android SDK licenses, or edit the inspected project.

## Report data flow

The CLI renders public-IP fields directly. It does not merge them into `DiagnosticResult`, and the report writer accepts `DiagnosticResult` rows plus an optional, explicitly requested local-environment object. The result row is projected onto `DiagnosticResult` dataclass fields before serialization. CSV contains endpoint rows; JSON additionally contains the optional environment inventory.

Environment output can contain local paths and project diagnostics. Review JSON reports before sharing them outside the local machine.

## Failure isolation

A malformed endpoint is rejected during catalog validation. An endpoint runtime exception is converted into an `INTERNAL_ERROR` result so other endpoints can complete. An unavailable public endpoint does not terminate the run. Environment command timeouts and non-zero exits are captured as per-tool or per-project-check results.

## Non-goals

The architecture intentionally excludes port-range scanning, vulnerability testing, authentication, package downloads, access-control bypass, private-network discovery, automatic SDK repair, remote report submission, continuous monitoring, and application-specific correctness proofs.
