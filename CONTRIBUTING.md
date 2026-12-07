# Contributing

Thank you for considering a contribution to Network-Diagnostics.

## Development requirements

- Python 3.10 or newer
- Standard library only for runtime code
- No live public-service dependency in automated tests

## Change expectations

- Keep endpoint data in `config/endpoints.json` rather than embedding provider URLs in diagnostic logic.
- Preserve the two-stage consent workflow.
- Preserve public-address validation and address-pinned network connections.
- Keep TLS certificate and hostname verification enabled.
- Bound concurrency, socket timeouts, command timeouts, and response reads.
- Never add credential collection, authentication, port-range scanning, exploitation, or automated report uploads.
- Keep public-IP and GeoIP values out of report models and serializers.
- Avoid introducing third-party dependencies without a compelling and documented reason.
- Add offline unit tests for every new diagnostic or parsing behavior.
- Ensure generated reports do not contain secret-bearing values.
- Keep programming-language source free of comments and docstrings in accordance with the project contribution convention.

## Validation

```bash
python -m compileall -q src tests network_diagnostics.py
python -m unittest discover -v
python network_diagnostics.py --list-categories
```

Do not run live public-endpoint diagnostics as part of unit tests. Use an isolated local test server for integration checks.

## Pull requests

Include the motivation, behavior change, tests run, operating systems affected, and any security or privacy implications. For catalog additions, include the vendor documentation source used to verify the URL.
