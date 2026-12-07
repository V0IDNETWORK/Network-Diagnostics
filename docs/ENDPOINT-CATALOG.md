# Endpoint Catalog

## Catalog contract

The catalog is stored in `config/endpoints.json` and is loaded independently from the diagnostic engine.

Each entry has this structure:

```json
{
  "category": "Android Studio & Android SDK",
  "provider": "ANDROID",
  "name": "Google Maven repository",
  "url": "https://dl.google.com/dl/android/maven2/",
  "test_type": "dns_tcp_https_tls",
  "description": "Canonical Google Maven repository used by Android and AndroidX dependencies.",
  "enabled": true
}
```

`category`, `provider`, `name`, and `url` must be non-empty strings. `test_type` and `description` are metadata. `enabled` must be `true` for the endpoint to be selected. Duplicate URLs are ignored by the loader.

## Current catalog groups

- Android Studio & Android SDK
- CDN, DNS, certificates & networking
- Cloud, VPS, object storage & data centers
- Containers, virtualization & infrastructure
- Databases, messaging, observability & developer APIs
- Documentation, education & developer communities
- Flutter, Dart & cross-platform
- Game development, graphics & hardware SDKs
- Git, source control & collaboration
- Google, Android & Firebase
- Gradle, JVM & build infrastructure
- IDE platforms & extension marketplaces
- Java, Kotlin, Gradle & .NET
- Linux distributions & open-source mirrors
- Node.js, JavaScript & frontend
- PHP, Ruby, Rust, Go & other ecosystems
- Python, data science & AI tooling

The exact catalog count is validated by the catalog itself; categories may evolve as endpoints are maintained.

## Curation requirements

1. Prefer canonical vendor documentation, repository, artifact, or distribution URLs.
2. Verify new endpoint hosts against provider-owned documentation before adding them.
3. Do not invent regional hostnames or guess undocumented infrastructure names.
4. Do not include authenticated API routes, API keys, passwords, cookies, presigned URLs, or user-specific project hosts.
5. Do not add localhost, private IP, link-local, or internal DNS targets to the public catalog.
6. Use URLs that are safe to probe with a lightweight `HEAD` request and a maximum 1 KiB ranged `GET` fallback.
7. Document endpoint purpose and expected service family.
8. Treat HTTP application statuses as service responses, not automatically as transport failures.

## Local validation

```bash
python -m unittest discover -v
python network_diagnostics.py --list-categories
```

Catalog validation checks URL syntax and duplicate entries. Runtime address policy is applied after DNS resolution. A catalog entry being syntactically valid does not certify that the provider still operates it or that it is reachable from every region.
