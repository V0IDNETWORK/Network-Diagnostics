from __future__ import annotations
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from . import __version__
from .models import DiagnosticResult
LIMITATIONS = 'Network-Diagnostics tests a configurable catalog of representative public endpoints, not every server, data center, IP address, API route, or region. Results can vary by location, ISP, DNS resolver, proxy/VPN state, endpoint policy, and time. HTTP 401/403/404/429 and other HTTP responses generally prove that an HTTP server was reached; they do not automatically mean network connectivity failed. Local toolchain checks identify installed tooling and optionally execute explicitly requested local project checks; they do not prove that a complete production build succeeds.'

def _diagnostic_rows(results: Iterable[DiagnosticResult]) -> list[dict]:
    allowed_fields = set(DiagnosticResult.__dataclass_fields__.keys())
    return [{key: value for key, value in item.to_dict().items() if key in allowed_fields} for item in results]

def build_report(results: Iterable[DiagnosticResult], environment: dict | None=None) -> dict:
    return build_report_from_rows(_diagnostic_rows(results), environment)

def save_reports(results: Iterable[DiagnosticResult], output_prefix: str | Path, environment: dict | None=None) -> tuple[Path, Path]:
    prefix = Path(output_prefix).expanduser()
    if prefix.suffix.lower() in {'.json', '.csv'}:
        prefix = prefix.with_suffix('')
    prefix.parent.mkdir(parents=True, exist_ok=True)
    rows = _diagnostic_rows(results)
    report = build_report_from_rows(rows, environment)
    json_path = prefix.with_suffix('.json')
    csv_path = prefix.with_suffix('.csv')
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    fieldnames = list(DiagnosticResult.__dataclass_fields__.keys())
    with csv_path.open('w', newline='', encoding='utf-8-sig') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items() if key in fieldnames})
    return (json_path, csv_path)

def build_report_from_rows(rows: list[dict], environment: dict | None=None) -> dict:
    allowed_fields = set(DiagnosticResult.__dataclass_fields__.keys())
    rows = [{key: value for key, value in row.items() if key in allowed_fields} for row in rows]
    counts: dict[str, int] = {}
    for row in rows:
        status = row.get('final_status', 'UNKNOWN')
        counts[status] = counts.get(status, 0) + 1
    reachable = sum((1 for row in rows if row.get('https_status') == 'REACHABLE'))
    report = {'tool': 'Network-Diagnostics', 'version': __version__, 'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'summary': {'total': len(rows), 'http_reachable': reachable, 'http_not_reachable': len(rows) - reachable, 'dns_failed': sum((1 for row in rows if row.get('dns_status') in {'FAILED', 'TIMEOUT'})), 'by_final_status': counts}, 'results': rows, 'limitations': LIMITATIONS, 'privacy': 'Reports contain diagnostic results only, with an optional allowlisted local environment section. Public IP lookup and approximate GeoIP information are never exported.'}
    if environment is not None:
        report['environment'] = _sanitize_environment(environment)
    return report

def _sanitize_command_result(value: dict) -> dict:
    allowed = {'status', 'return_code', 'output'}
    return {key: value[key] for key in allowed if key in value}

def _sanitize_environment(value: dict) -> dict:
    if not isinstance(value, dict):
        return {}
    result: dict = {}
    for key in ('generated_platform', 'python_version'):
        if isinstance(value.get(key), str):
            result[key] = value[key]
    project = value.get('project')
    if isinstance(project, dict):
        marker_names = {'flutter_manifest', 'gradle_settings', 'gradle_build', 'android_manifest', 'android_local_properties', 'flutter_tests', 'gradle_wrapper'}
        markers = project.get('markers') if isinstance(project.get('markers'), dict) else {}
        result['project'] = {'path': project.get('path'), 'flutter_project': bool(project.get('flutter_project')), 'android_gradle_project': bool(project.get('android_gradle_project')), 'gradle_wrapper': project.get('gradle_wrapper'), 'markers': {key: bool(markers[key]) for key in marker_names if key in markers}}
    tools = value.get('tools')
    if isinstance(tools, dict):
        tool_fields = {'detected', 'path', 'status', 'version', 'channel', 'dart_version'}
        clean_tools = {}
        for name, tool in tools.items():
            if isinstance(name, str) and isinstance(tool, dict):
                clean = {key: tool[key] for key in tool_fields if key in tool}
                if isinstance(tool.get('probe'), dict):
                    clean['probe'] = _sanitize_command_result(tool['probe'])
                clean_tools[name] = clean
        result['tools'] = clean_tools
    sdk = value.get('android_sdk')
    if isinstance(sdk, dict):
        components = sdk.get('components') if isinstance(sdk.get('components'), dict) else {}
        result['android_sdk'] = {'status': sdk.get('status'), 'path': sdk.get('path'), 'platforms': sdk.get('platforms', []), 'build_tools': sdk.get('build_tools', []), 'system_images': sdk.get('system_images', []), 'components': {key: bool(item) for key, item in components.items() if isinstance(key, str)}}
    proxy = value.get('proxy_environment')
    if isinstance(proxy, dict):
        result['proxy_environment'] = {key: bool(item) for key, item in proxy.items() if key in {'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY', 'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy'}}
    for key in ('adb_devices', 'android_avds', 'flutter_doctor'):
        if isinstance(value.get(key), dict):
            result[key] = _sanitize_command_result(value[key])
    checks = value.get('project_checks')
    if isinstance(checks, list):
        result['project_checks'] = []
        for item in checks:
            if isinstance(item, dict):
                clean = {key: item[key] for key in ('name', 'command', 'status', 'return_code', 'output') if key in item}
                result['project_checks'].append(clean)
    return result
