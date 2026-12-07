# Network-Diagnostics

**V0IDNETWORK · Developer Infrastructure Diagnostics · MIT License · Python 3.10+**

Network-Diagnostics is a standard-library-first diagnostic framework for investigating connectivity and local development-toolchain failures. It combines bounded DNS resolution, address-policy validation, direct TCP checks, verified TLS handshakes, lightweight HTTP transactions, endpoint-specific measurements, local SDK discovery, optional Flutter diagnostics, offline project validation, and privacy-filtered JSON/CSV reporting.

The endpoint catalog contains **390 unique public URLs across 17 categories**. It is intentionally representative, configurable, and non-exhaustive. It does not claim to test every host, IP address, region, edge location, API route, mirror, or data center operated by a provider.

## Engineering objectives

- Separate transport reachability from application-layer responses.
- Preserve TLS certificate and hostname verification.
- Pin HTTP transactions to addresses validated by the resolver and public-target policy.
- Limit concurrency, per-host request frequency, timeouts, response reads, and sample counts.
- Keep endpoint data independent from diagnostic implementation.
- Require affirmative consent before optional public-IP disclosure and before endpoint traffic.
- Keep public-IP and GeoIP data outside all exported reports.
- Make local toolchain inspection distinct from remote service probing.
- Make project test execution explicit, bounded, and non-downloading by default.

## Diagnostic coverage

| Domain | Representative coverage |
|---|---|
| Cloud and hosting | AWS, Azure, Google Cloud, Oracle, IBM, Alibaba, Tencent, Huawei, DigitalOcean, Hetzner, OVHcloud, Akamai, Scaleway, IONOS, Render, Fly.io, Railway, Vercel, Netlify |
| Source control | GitHub, GitLab, Bitbucket, Codeberg, SourceHut, GitHub API, raw content, releases, package and container registries |
| Python and data | Python.org, PyPI, Python package file CDN, Conda, uv, Poetry, Jupyter, NumPy, pandas, SciPy |
| JavaScript and web | Node.js, npm, Yarn, pnpm, Deno, Bun, React, Vue, Angular, Svelte, Vite, Next.js, Astro, TypeScript |
| Flutter and Dart | Flutter SDK and release metadata, Flutter documentation, Dart SDK and API documentation, pub.dev package metadata, Google Cloud Storage, CocoaPods and Swift package infrastructure |
| Android Studio and SDK | Android Studio portal, SDK repository metadata, system image metadata, add-on metadata, Google Maven, AndroidX documentation, Android source |
| JVM and build systems | Java, Kotlin, Maven Central, Google Maven, Gradle distributions, Gradle documentation, Gradle Plugin Portal, Gradle artifact repository, JitPack |
| IDEs and extensions | Android Studio download infrastructure, JetBrains IDE downloads, JetBrains plugin marketplace and artifact CDN, Visual Studio Code and Marketplace |
| AI and ML | OpenAI, Anthropic, Gemini, Hugging Face, Replicate, Mistral, Cohere, PyTorch, TensorFlow, ONNX, Ollama |
| Containers and DevOps | Docker Hub, OCI registry endpoints, GHCR, GitLab Registry, Quay, Kubernetes, Helm, Terraform, HashiCorp, Ansible |
| CDN and trust infrastructure | Cloudflare, Fastly, jsDelivr, unpkg, cdnjs, DNS-over-HTTPS endpoints, certificate authorities |
| Databases and backend | PostgreSQL, MySQL, MariaDB, MongoDB, Redis, Elasticsearch, OpenSearch, Supabase, Firebase, Neon, PlanetScale |
| Operating systems | Ubuntu, Debian, Fedora, Arch, Alpine, Linux Kernel, FreeBSD, OpenBSD, NixOS, Homebrew, Chocolatey, Scoop, Winget |
| Documentation and security | MDN, W3C, Stack Overflow, Read the Docs, OWASP, CVE, NVD, MITRE, HackerOne, Bugcrowd |
| Game and graphics development | Unity, Unreal Engine, Godot, Steamworks, Vulkan, Khronos, DirectX, NVIDIA Developer, AMD GPUOpen |

The catalog is editable at `config/endpoints.json`. Endpoint entries contain category, provider, name, URL, test type, description, and enabled state.

## Flutter, Android Studio, and local toolchain analysis

Remote endpoint checks determine whether representative documentation, SDK distribution, package, plugin, and dependency services are reachable from the current network. They do not prove that a local project can compile.

The optional local environment audit detects available executables and installation metadata for:

- Flutter SDK and Dart SDK
- Android Studio
- Android SDK, SDK platforms, build-tools, platform-tools, command-line tools, emulator and system images
- Android Debug Bridge, connected device inventory, and configured AVD inventory
- Java JDK, Kotlin compiler, Gradle, and Maven
- Node.js, npm, Docker, and .NET SDK
- Git, Visual Studio Code, and JetBrains Toolbox
- Proxy environment-variable presence without exposing proxy values

When `--project-tests` is explicitly selected, project discovery checks the chosen directory for Flutter and Gradle project markers. It may run:

- `flutter analyze --no-pub`
- `flutter test --no-pub` when a `test/` directory exists
- `gradlew test --offline` when a Gradle wrapper is present

Flutter's `--no-pub` flag and Gradle's `--offline` mode prevent these project checks from initiating dependency downloads. Missing dependencies may therefore cause a check to fail or be skipped; this is reported as a project validation result, not a network reachability verdict.

`--flutter-doctor` explicitly runs `flutter doctor -v` after the network-consent workflow. Flutter Doctor may perform additional network checks. It is separate from project test execution.

The environment audit does not install SDKs, alter PATH, write Android Studio settings, accept licenses, create emulators, modify project files, or launch the Android Studio graphical interface. The opt-in Flutter and Gradle project checks execute project build scripts and test code; run them only against project files you trust.

## Requirements

- Python 3.10 or newer
- Windows 10/11, Linux, or macOS where Python and the relevant tools are available
- No third-party Python packages
- Optional: Flutter, Dart, Android Studio, Android SDK, Java, Gradle, ADB, Git, and an IDE for corresponding local checks

## Installation and execution

### Windows

1. Download or clone this repository.
2. Extract the archive.
3. Run `Run-Network-Diagnostics.bat`.
4. Approve or decline the consent prompts.

The launcher checks Python, creates a local `.venv` when required, and starts the program. It does not require administrator privileges and does not install Python dependencies.

Examples from CMD or PowerShell:

```powershell
Run-Network-Diagnostics.bat --skip-ip-info --limit 40
Run-Network-Diagnostics.bat --skip-ip-info --environment
Run-Network-Diagnostics.bat --skip-ip-info --environment --project-tests --project-dir "C:\Work\MyFlutterApp"
Run-Network-Diagnostics.bat --skip-ip-info --environment --flutter-doctor --project-dir "C:\Work\MyFlutterApp"
```

### Linux and macOS

```bash
git clone https://github.com/V0IDNETWORK/Network-Diagnostics.git
cd Network-Diagnostics
python3 network_diagnostics.py --version
python3 network_diagnostics.py --skip-ip-info --limit 40
```

The tool is standard-library-only. A virtual environment is optional:

```bash
python3 -m venv .venv
source .venv/bin/activate
python network_diagnostics.py --skip-ip-info --environment
```

### Offline test suite

```bash
python -m compileall -q src tests network_diagnostics.py
python -m unittest discover -v
```

The automated test suite mocks network operations and uses local-only integration checks. It does not depend on live public endpoints.

## CLI reference

| Option | Description |
|---|---|
| `--timeout SECONDS` | Per-connection timeout, from 0.2 to 60 seconds |
| `--workers COUNT` | Concurrent endpoint workers, from 1 to 64 |
| `--samples COUNT` | Timing sample count, from 1 to 3; default is 2 |
| `--output PATH` | Report prefix; `.json` and `.csv` are generated |
| `--url URL` | Add a custom HTTP(S) URL; repeatable |
| `--limit COUNT` | Limit the number of enabled catalog entries selected |
| `--category NAME` | Select one or more exact catalog categories |
| `--ipv4` | Resolve and test IPv4 addresses only |
| `--ipv6` | Resolve and test IPv6 addresses only |
| `--skip-ip-info` | Skip optional public-IP lookup; does not skip diagnostics consent |
| `--allow-private` | Allow approved non-global destinations for custom URLs only |
| `--environment` / `--toolchain` | Inspect local developer tools and Android SDK components |
| `--project-tests` | Run Flutter project checks and offline Gradle tests when project markers exist |
| `--flutter-doctor` | Run `flutter doctor -v` after consent |
| `--project-dir PATH` | Choose the local project directory; default is the current directory |
| `--project-timeout SECONDS` | Timeout for each project command, from 10 to 600 seconds |
| `--list-categories` | List catalog categories without network activity |
| `--version` | Print the application version |

Example: run a targeted Flutter and Android toolchain review while testing 60 public endpoints:

```bash
python network_diagnostics.py --skip-ip-info --environment --project-tests --category "Flutter, Dart & cross-platform" --category "Android Studio & Android SDK" --category "Gradle, JVM & build infrastructure" --limit 60 --samples 3 --workers 8 --project-dir ./mobile-app
```

The interactive diagnostic consent prompt remains mandatory for every run that performs endpoint checks, including runs using `--skip-ip-info`.

## Consent and privacy model

### Stage A: public IP intelligence

Unless `--skip-ip-info` is used, the application explains the optional request to `https://ipwho.is/`. The provider receives the user's public IP address. It may return approximate country, region, city, ISP, organization, ASN, coordinates, time zone, or postal-code information. This is GeoIP data, not GPS and not a verified street address.

No IP lookup occurs until the user types `y` or `yes`. The user may decline and exit. After a successful lookup, the user must separately confirm whether to continue.

### Stage B: endpoint diagnostics

Before any catalog or custom endpoint is contacted, the application describes the requested operations and requires explicit affirmative consent. The checks include DNS resolution, direct TCP connection checks, TLS handshakes, and lightweight HTTP transactions. When enabled, the consent text also describes the environment and project checks, including Flutter Doctor.

Declining Stage B means no selected endpoint is contacted. `--skip-ip-info` bypasses only Stage A; it never bypasses Stage B.

### Report privacy

The public IP lookup module returns display-only fields to the CLI. The report writer receives diagnostic result objects and optional local environment metadata only. Public IP, ISP, ASN, approximate coordinates, city, region, and GeoIP postal information are not included in JSON or CSV output. Reports are written locally and are never uploaded automatically.

The diagnostic report includes destination hostnames and resolved destination IPs because they are part of the network measurements. Local environment reports can include local installation paths. Review reports before sharing them publicly.

## Network measurement model

1. **URL validation:** accepts HTTP and HTTPS URLs, rejects embedded credentials, fragments, and common secret-bearing query parameter names.
2. **DNS:** uses the operating-system resolver, records returned IPv4/IPv6 addresses, and measures resolver latency.
3. **Address policy:** rejects loopback, private, link-local, multicast, unspecified, reserved, and other non-global results by default. `--allow-private` is restricted to custom URLs and does not permit multicast or reserved destinations.
4. **TCP:** connects directly to the destination port using already validated address records.
5. **TLS:** uses the system trust store and hostname validation; certificate validity dates are recorded when available.
6. **HTTP:** sends `HEAD`; for `405` or `501`, it falls back to a bounded range request and reads at most 1 KiB.
7. **Timing:** stores minimum, average, maximum, and sample count for DNS, TCP, TLS, and HTTP measurements.
8. **Rate control:** bounds concurrency and spaces checks to the same hostname.

HTTP reachability and application semantics are interpreted separately:

| HTTP result | Interpretation |
|---|---|
| 2xx | Server returned a successful response |
| 3xx | Server is reachable and returned a redirect |
| 401 | Server is reachable; authentication is required |
| 403 | Server is reachable; access is forbidden by application or policy |
| 404 | Server is reachable; the requested resource was not found |
| 405 / 501 | Server is reachable; method fallback may be attempted |
| 429 | Server is reachable; rate limiting was encountered |
| Other 4xx/5xx | Server is reachable and returned an application-layer response |
| DNS failure | Hostname resolution failed or was blocked by the target policy |
| TCP timeout/refusal | Transport connection did not complete |
| TLS/certificate error | TCP may be available, but secure session establishment or certificate validation failed |

A successful check to a documentation URL does not prove that every API operation, package download, authenticated endpoint, or application workflow is usable. Some hosts reject automated requests, rate-limit clients, or respond differently by region.

## Report schema

The JSON report includes:

- Application version and UTC generation timestamp
- Aggregate counts and per-status totals
- Endpoint category, provider, name, URL, and hostname
- DNS addresses, timings, status, and error detail
- TCP port, timings, status, and error detail
- TLS status, certificate validity dates, timings, and error detail
- HTTP status, method, final URL, timings, and error detail
- Final diagnostic classification and interpretation
- Optional local environment inventory and project-check results
- Limitations and privacy metadata

CSV contains one row per endpoint. Nested lists and timing objects are serialized as JSON cells. The environment inventory is included in JSON only.

## Endpoint catalog maintenance

Edit `config/endpoints.json`. Each enabled endpoint must include non-empty `category`, `provider`, `name`, and `url` fields. `test_type`, `description`, and `enabled` are also supported. Use vendor-owned public service URLs or documented repository URLs. Do not add guessed hostnames, authenticated URLs, presigned links, private targets, or endpoints requiring secrets.

Before submitting a catalog change, verify the URL against the provider's documentation and run the offline suite:

```bash
python -m unittest discover -v
python network_diagnostics.py --list-categories
```

The catalog validator checks URL structure and duplicate URL entries. It does not continuously certify endpoint ownership or availability.

## Security boundaries and limitations

- No port-range scans, vulnerability exploitation, credential collection, authentication, or access-control bypass.
- No automatic downloads of large packages, SDKs, or container images.
- No report uploads or telemetry service.
- No private-target requests by default.
- No TLS verification bypass.
- No shell execution for local tool discovery or project validation.
- Project test commands are opt-in, execute selected project build scripts, and run in the selected project directory. Only run them on trusted source trees.
- Gradle project checks are offline; Flutter project checks use `--no-pub`.
- Flutter Doctor is separately opt-in and may perform additional network checks.
- The tool does not install, update, or repair developer tools.
- Results are snapshots, not service-level agreements or proof of end-to-end application correctness.

## Troubleshooting

**DNS succeeds but TCP fails:** inspect firewall policy, captive portals, DNS split-horizon behavior, ISP filtering, destination port policy, or proxy-only network requirements.

**TCP succeeds but TLS fails:** inspect system clock, root certificate store, TLS inspection gateways, endpoint certificate state, SNI handling, and corporate trust configuration.

**HTTP 401/403/404/429 appears:** the HTTP service was reached. Interpret the application response separately from transport connectivity.

**Flutter SDK is not detected:** verify `flutter` is on PATH and that the terminal was restarted after installation. Run `flutter --version` manually.

**Android SDK is not detected:** verify `ANDROID_HOME` or `ANDROID_SDK_ROOT`, or install the SDK in the default operating-system location. Confirm that `platform-tools`, `platforms`, and `build-tools` exist.

**ADB lists no devices:** verify an emulator is running or a physical device is authorized for USB debugging. Device enumeration is local and does not establish internet connectivity.

**Flutter project checks report missing dependencies:** those checks run with `--no-pub` to avoid dependency downloads. Resolve packages separately under your own workflow, then rerun the analysis and tests.

**Gradle tests report missing cached modules:** Gradle runs with `--offline`; use your normal dependency-management process to populate caches before retrying.

**Some endpoints fail:** endpoint operators can change infrastructure, block automation, or behave differently by location, ISP, resolver, VPN, and time. A catalog result is not a global outage determination.

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for module responsibilities, execution phases, and data flow. See [`docs/ENDPOINT-CATALOG.md`](docs/ENDPOINT-CATALOG.md) for catalog schema and curation policy.

## Upstream technical references

- [Flutter networking documentation](https://docs.flutter.dev/data-and-backend/networking)
- [Flutter Linux SDK release metadata](https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json)
- [Android SDK Manager documentation](https://developer.android.com/tools/sdkmanager)
- [Android remote repositories](https://developer.android.com/build/remote-repositories)
- [Gradle repository declaration model](https://docs.gradle.org/current/userguide/declaring_repositories_basics.html)
- [JetBrains IDE network access requirements](https://www.jetbrains.com/help/ide-services-cloud/network-access-requirements.html)
- [JetBrains IDE firewall and proxy allowlist](https://support.jetbrains.com/hc/en-us/articles/40250675463570-Firewall-or-proxy-allowlist-for-IntelliJ-based-IDEs-required-hosts-and-ports)

## Contributing

Review `CONTRIBUTING.md` before proposing changes. Security-sensitive changes must preserve explicit consent, public-address validation, TLS verification, bounded I/O, and report privacy.

## License

MIT. See [`LICENSE`](LICENSE).
