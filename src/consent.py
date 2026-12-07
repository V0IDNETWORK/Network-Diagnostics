from __future__ import annotations
from collections.abc import Callable
InputFn = Callable[[str], str]

def ask_yes_no(prompt: str, input_fn: InputFn=input) -> bool:
    try:
        answer = input_fn(prompt).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer in {'y', 'yes'}

def request_ip_info_consent(input_fn: InputFn=input) -> bool:
    print('\n[Stage A/2 — Optional public IP intelligence]')
    print('Network-Diagnostics can query https://ipwho.is/ to display public IP and approximate network information.')
    print('The request reveals your public IP address to that provider. Returned location is approximate GeoIP data,')
    print('not GPS and not a verified street address. No lookup occurs unless you explicitly agree.')
    print('You may decline and exit without running any diagnostics.')
    return ask_yes_no('Allow the public IP information lookup? [y/N]: ', input_fn)

def request_diagnostics_consent(input_fn: InputFn=input, environment_requested: bool=False, project_tests: bool=False, flutter_doctor: bool=False) -> bool:
    print('\n[Stage B/2 — Network diagnostics consent]')
    print('After you agree, Network-Diagnostics will contact the enabled public endpoints selected in the catalog')
    print('and any custom URLs supplied. It performs DNS lookups, TCP connection checks, TLS handshakes,')
    print('and lightweight HTTPS requests. It does not authenticate, scan port ranges, exploit vulnerabilities,')
    print('bypass access restrictions, download large files, modify remote systems, or upload reports.')
    print('Private and loopback addresses are blocked by default. Local/private destinations are permitted only')
    print('for custom URLs when --allow-private is explicitly enabled.')
    if environment_requested:
        print('The requested environment audit inspects local tool installations, Android SDK components, and project markers.')
    if project_tests:
        print('Project validation may run flutter analyze --no-pub, flutter test --no-pub, and gradlew test --offline.')
        print('These project test commands use existing local dependencies and do not request dependency downloads.')
    if flutter_doctor:
        print('Flutter Doctor will run with verbose diagnostics and may perform additional network checks.')
    print('Reports are written to the selected local output path. Public IP and approximate GeoIP fields are excluded.')
    return ask_yes_no('I understand and explicitly consent to run these diagnostics? [y/N]: ', input_fn)
