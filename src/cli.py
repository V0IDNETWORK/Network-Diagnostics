from __future__ import annotations
import argparse
import concurrent.futures
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from . import __version__
from .catalog import CatalogError, available_categories, load_catalog
from .consent import ask_yes_no, request_diagnostics_consent, request_ip_info_consent
from .diagnostics import HostRateLimiter, diagnose_endpoint
from .environment import run_environment_diagnostics
from .ip_info import lookup_public_ip
from .models import DiagnosticResult, Endpoint
from .reporter import save_reports
from .safety import UnsafeTargetError, parse_target_url

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='Network-Diagnostics', description='Advanced privacy-conscious network and developer toolchain diagnostics.', epilog='Network diagnostics always require interactive consent. --skip-ip-info skips only the optional GeoIP lookup.')
    parser.add_argument('--timeout', type=float, default=5.0, help='Per-connection timeout in seconds (0.2-60)')
    parser.add_argument('--workers', type=int, default=12, help='Maximum concurrent endpoint workers (1-64)')
    parser.add_argument('--samples', type=int, default=2, help='Timing samples per endpoint (1-3)')
    parser.add_argument('--output', default='reports/network-diagnostics-report', help='Output path/prefix; writes .json and .csv')
    parser.add_argument('--url', action='append', default=[], help='Custom HTTP(S) URL; may be supplied more than once')
    parser.add_argument('--limit', type=int, help='Test at most N enabled catalog endpoints')
    parser.add_argument('--category', action='append', default=[], help='Only test this category; may be repeated')
    parser.add_argument('--ipv4', action='store_true', help='Use IPv4 DNS answers only')
    parser.add_argument('--ipv6', action='store_true', help='Use IPv6 DNS answers only')
    parser.add_argument('--skip-ip-info', action='store_true', help='Skip optional public IP information lookup')
    parser.add_argument('--allow-private', action='store_true', help='Allow private/loopback destinations for custom URLs only')
    parser.add_argument('--environment', '--toolchain', action='store_true', help='Inspect local Flutter, Android, Java, Gradle, IDE and developer toolchains')
    parser.add_argument('--project-tests', action='store_true', help='Run detected Flutter checks and offline Gradle tests in --project-dir')
    parser.add_argument('--flutter-doctor', action='store_true', help='Run flutter doctor -v after network consent')
    parser.add_argument('--project-dir', default='.', help='Project directory for toolchain and build checks')
    parser.add_argument('--project-timeout', type=float, default=180.0, help='Timeout for each local project command (10-600 seconds)')
    parser.add_argument('--list-categories', action='store_true', help='List available endpoint categories and exit')
    parser.add_argument('--version', action='version', version=f'Network-Diagnostics {__version__}')
    return parser

def _validate_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not 0.2 <= args.timeout <= 60:
        parser.error('--timeout must be between 0.2 and 60 seconds')
    if not 1 <= args.workers <= 64:
        parser.error('--workers must be between 1 and 64')
    if not 1 <= args.samples <= 3:
        parser.error('--samples must be between 1 and 3')
    if args.limit is not None and args.limit < 1:
        parser.error('--limit must be at least 1')
    if not 10 <= args.project_timeout <= 600:
        parser.error('--project-timeout must be between 10 and 600 seconds')
    if args.ipv4 and args.ipv6:
        parser.error('--ipv4 and --ipv6 cannot be used together')
    for index, url in enumerate(args.url, start=1):
        try:
            parse_target_url(url)
        except UnsafeTargetError as exc:
            parser.error(f'Invalid --url entry #{index}: {exc}')
    if (args.environment or args.project_tests or args.flutter_doctor) and (not Path(args.project_dir).expanduser().is_dir()):
        parser.error('--project-dir must point to an existing directory')

def _display_ip_info(info: dict | None, error: str | None) -> None:
    print('\nPublic IP information (display only; excluded from reports):')
    if error:
        print(f'  Lookup unavailable: {error}')
        return
    if not info:
        print('  Provider returned no available fields.')
        return
    for label, value in info.items():
        print(f'  {label}: {value}')

def _print_banner(catalog_total: int, custom_total: int, environment_requested: bool) -> None:
    print('=' * 84)
    print(f' Network-Diagnostics v{__version__}')
    print(' V0IDNETWORK | Advanced Developer Network & Toolchain Diagnostics | MIT')
    print(f' {catalog_total + custom_total} endpoint(s): {catalog_total} catalog + {custom_total} custom')
    print(f" Local environment audit: {('enabled' if environment_requested else 'disabled')}")
    print('=' * 84)
    print('DNS + TCP + TLS + HTTP(S) + optional Flutter/Android/Gradle project validation\n')

def _make_custom_endpoints(urls: list[str]) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for index, url in enumerate(urls, start=1):
        host, _, _ = parse_target_url(url)
        endpoints.append(Endpoint(category='Custom URLs', provider=host, name=f'Custom URL {index}', url=url, description='User-supplied custom endpoint.', source='custom'))
    return endpoints

def _status_mark(result) -> str:
    if result.https_status == 'REACHABLE':
        return 'OK'
    if result.dns_status in {'FAILED', 'TIMEOUT'}:
        return 'DNS FAIL'
    if result.dns_status == 'BLOCKED':
        return 'BLOCKED'
    return 'FAIL'

def run_diagnostics(endpoints: list[Endpoint], args: argparse.Namespace) -> list:
    results = []
    limiter = HostRateLimiter()
    completed = 0
    total = len(endpoints)
    success = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {pool.submit(diagnose_endpoint, endpoint, args.timeout, args.samples, args.ipv4, args.ipv6, args.allow_private, limiter): endpoint for endpoint in endpoints}
        try:
            for future in concurrent.futures.as_completed(future_map):
                endpoint = future_map[future]
                try:
                    result = future.result()
                except Exception as exc:
                    result = DiagnosticResult(datetime.now(timezone.utc).isoformat(), endpoint.category, endpoint.provider, endpoint.name, endpoint.url, urlsplit(endpoint.url).hostname or '', final_status='INTERNAL_ERROR', interpretation=f'Unexpected diagnostic error: {exc}')
                results.append(result)
                completed += 1
                if result.https_status == 'REACHABLE':
                    success += 1
                pct = int(completed * 100 / max(total, 1))
                bar_width = 28
                bar = '#' * (pct * bar_width // 100) + '-' * (bar_width - pct * bar_width // 100)
                elapsed = result.http_timing.get('average_ms')
                elapsed_display = '-' if elapsed is None else f'{elapsed:.2f}'
                print(f"[{bar}] {pct:3d}% {completed:>3}/{total:<3} [{_status_mark(result):8}] {endpoint.category[:23]:23} | {endpoint.name[:28]:28} | HTTP {str(result.http_status_code or '-'):>3} | {elapsed_display:>8} ms")
                errors = (result.dns_error, result.tcp_error, result.tls_error, result.http_error)
                detail = ' | '.join((item for item in errors if item))
                if detail:
                    print(f'    {detail[:220]}')
        except KeyboardInterrupt:
            print('\nCtrl+C received. Cancelling queued work; active socket checks will finish or time out.')
            for future in future_map:
                future.cancel()
    results.sort(key=lambda item: (item.category.casefold(), item.name.casefold()))
    print(f'\nCompleted: {len(results)}/{total}; HTTP-reachable: {success}; not HTTP-reachable: {len(results) - success}')
    return results

def _print_environment(environment: dict) -> None:
    tools = environment.get('tools', {})
    print('\nLocal developer toolchain inventory')
    for name, result in tools.items():
        status = result.get('status', 'UNKNOWN')
        version = result.get('version') or ''
        print(f'  {status:10} {name:28} {version}')
    sdk = environment.get('android_sdk', {})
    print(f"  Android SDK: {sdk.get('status', 'UNKNOWN')} {sdk.get('path') or ''}")
    project = environment.get('project', {})
    print(f"  Project markers: Flutter={project.get('flutter_project')} Android/Gradle={project.get('android_gradle_project')}")
    for check in environment.get('project_checks', []):
        print(f"  Project check: {check.get('status')} | {check.get('name')}")
        output = check.get('output', '').strip()
        if output:
            print(f'    {output.splitlines()[-1][:220]}')
    doctor = environment.get('flutter_doctor')
    if doctor:
        print(f"  Flutter Doctor: {doctor.get('status')} (exit={doctor.get('return_code')})")

def main(argv: list[str] | None=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    _validate_args(args, parser)
    try:
        catalog = load_catalog()
    except CatalogError as exc:
        print(f'Catalog error: {exc}', file=sys.stderr)
        return 2
    if args.list_categories:
        for category in available_categories(catalog):
            print(category)
        return 0
    selected = catalog
    if args.category:
        wanted = {item.casefold() for item in args.category}
        known = {item.casefold() for item in available_categories(catalog)}
        unknown = wanted - known
        if unknown:
            parser.error('Unknown category name(s): ' + ', '.join(sorted(unknown)))
        selected = [item for item in selected if item.category.casefold() in wanted]
    if args.limit:
        selected = selected[:args.limit]
    custom = _make_custom_endpoints(args.url)
    endpoints = selected + custom
    if not endpoints:
        print('No endpoints selected. Use --list-categories to inspect the catalog.')
        return 0
    environment_requested = args.environment or args.project_tests or args.flutter_doctor
    _print_banner(len(selected), len(custom), environment_requested)
    if not args.skip_ip_info:
        if not request_ip_info_consent():
            print('IP information consent declined. Exiting without making any lookup or running diagnostics.')
            return 0
        info, error = lookup_public_ip(timeout=min(args.timeout, 8.0))
        _display_ip_info(info, error)
        if not ask_yes_no('Continue to network diagnostic consent? [y/N]: '):
            print('Continuation declined. No endpoint diagnostics were run.')
            return 0
    else:
        print('Optional public IP lookup skipped by --skip-ip-info.\n')
    if not request_diagnostics_consent(environment_requested=environment_requested, project_tests=args.project_tests, flutter_doctor=args.flutter_doctor):
        print('Diagnostic consent declined. No catalog or custom endpoints were contacted.')
        return 0
    if args.allow_private:
        print('\nWARNING: --allow-private is active for custom URLs only. Verify each custom target is under your control.')
    environment = None
    if environment_requested:
        print('\nInspecting local developer toolchains and project configuration...\n')
        try:
            environment = run_environment_diagnostics(args.project_dir, run_project_tests=args.project_tests, run_flutter_doctor=args.flutter_doctor, timeout=args.project_timeout)
            _print_environment(environment)
        except (OSError, ValueError) as exc:
            print(f'Environment audit failed: {exc}', file=sys.stderr)
            environment = {'status': 'ERROR', 'error': str(exc)}
    print('\nStarting endpoint diagnostics...\n')
    results = run_diagnostics(endpoints, args)
    try:
        json_path, csv_path = save_reports(results, args.output, environment)
    except OSError as exc:
        print(f'Could not save reports: {exc}', file=sys.stderr)
        return 1
    print(f'\nJSON report: {json_path.resolve()}')
    print(f'CSV report : {csv_path.resolve()}')
    print('A received HTTP 401/403/404/429 response still demonstrates HTTP reachability.')
    print('Public IP and approximate GeoIP information were not included in either report.')
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
