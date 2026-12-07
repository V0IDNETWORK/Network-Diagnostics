from __future__ import annotations
import socket
import threading
import time
from datetime import datetime, timezone
from .dns_checker import check_dns
from .https_checker import check_http
from .models import DiagnosticResult, Endpoint, TimingStats
from .safety import parse_target_url
from .tcp_checker import check_tcp
from .tls_checker import check_tls

class HostRateLimiter:

    def __init__(self, interval_seconds: float=0.15):
        self.interval = max(0.0, interval_seconds)
        self._guard = threading.Lock()
        self._host_locks: dict[str, threading.Lock] = {}
        self._last: dict[str, float] = {}

    def wait(self, host: str) -> None:
        if self.interval <= 0:
            return
        with self._guard:
            host_lock = self._host_locks.setdefault(host, threading.Lock())
        with host_lock:
            with self._guard:
                delay = self.interval - (time.monotonic() - self._last.get(host, 0.0))
            if delay > 0:
                time.sleep(delay)
            with self._guard:
                self._last[host] = time.monotonic()

def _timing(values: list[float]) -> dict:
    return TimingStats.from_samples(values).__dict__

def _family_option(ipv4: bool, ipv6: bool) -> int:
    if ipv4 and ipv6:
        raise ValueError('--ipv4 and --ipv6 cannot be used together')
    if ipv4:
        return socket.AF_INET
    if ipv6:
        return socket.AF_INET6
    return socket.AF_UNSPEC

def diagnose_endpoint(endpoint: Endpoint, timeout: float=5.0, samples: int=1, ipv4: bool=False, ipv6: bool=False, allow_private: bool=False, rate_limiter: HostRateLimiter | None=None) -> DiagnosticResult:
    timestamp = datetime.now(timezone.utc).isoformat()
    host, port, scheme = parse_target_url(endpoint.url)
    result = DiagnosticResult(timestamp, endpoint.category, endpoint.provider, endpoint.name, endpoint.url, host)
    family = _family_option(ipv4, ipv6)
    if scheme != 'https':
        result.tls_status = 'NOT_APPLICABLE'
    dns_samples: list[float] = []
    addresses: list[tuple[int, str]] = []
    limiter = rate_limiter or HostRateLimiter(0)
    for _ in range(samples):
        limiter.wait(host)
        dns = check_dns(host, port, family=family, allow_private=allow_private and endpoint.source == 'custom')
        if dns.elapsed_ms is not None:
            dns_samples.append(dns.elapsed_ms)
        if dns.status != 'OK':
            result.dns_status = dns.status
            result.dns_error = dns.error
            result.dns_timing = _timing(dns_samples)
            result.final_status = 'BLOCKED' if dns.status == 'BLOCKED' else 'DNS_TIMEOUT' if dns.status == 'TIMEOUT' else 'DNS_FAILED'
            if dns.status == 'TIMEOUT':
                result.interpretation = 'DNS resolution timed out or the system resolver reported a temporary failure.'
            else:
                result.interpretation = 'Target was not tested because DNS resolution failed or the address was blocked by the public-target safety policy.'
            return result
        for address in dns.addresses:
            if address not in addresses:
                addresses.append(address)
    result.dns_status = 'OK'
    result.dns_ips = [address for _, address in addresses]
    result.dns_timing = _timing(dns_samples)
    result.tcp_port = port
    tcp_samples: list[float] = []
    tcp_errors: list[str] = []
    tcp_statuses: list[str] = []
    for _ in range(samples):
        limiter.wait(host)
        status, elapsed, error = check_tcp(addresses, port, timeout)
        tcp_statuses.append(status)
        if elapsed is not None:
            tcp_samples.append(elapsed)
        if error:
            tcp_errors.append(error)
    result.tcp_status = 'OK' if 'OK' in tcp_statuses else tcp_statuses[-1] if tcp_statuses else 'FAILED'
    result.tcp_timing = _timing(tcp_samples)
    result.tcp_error = '; '.join(tcp_errors)[:1000]
    if scheme == 'https':
        tls_samples: list[float] = []
        tls_errors: list[str] = []
        tls_statuses: list[str] = []
        for _ in range(samples):
            limiter.wait(host)
            status, not_before, not_after, elapsed, error = check_tls(host, addresses, port, timeout)
            tls_statuses.append(status)
            if elapsed is not None:
                tls_samples.append(elapsed)
            if not_before:
                result.tls_not_before = not_before
            if not_after:
                result.tls_not_after = not_after
            if error:
                tls_errors.append(error)
        result.tls_status = 'OK' if 'OK' in tls_statuses else tls_statuses[-1] if tls_statuses else 'FAILED'
        result.tls_timing = _timing(tls_samples)
        result.tls_error = '; '.join(tls_errors)[:1000]
    http_samples: list[float] = []
    http_errors: list[str] = []
    http_statuses: list[int] = []
    methods: list[str] = []
    final_urls: list[str] = []
    connection_statuses: list[str] = []
    for _ in range(samples):
        limiter.wait(host)
        status, code, method, final_url, elapsed, error = check_http(endpoint.url, addresses, timeout)
        connection_statuses.append(status)
        if elapsed is not None:
            http_samples.append(elapsed)
        if code is not None:
            http_statuses.append(code)
        if method:
            methods.append(method)
        if final_url:
            final_urls.append(final_url)
        if error:
            http_errors.append(error)
    result.https_status = 'REACHABLE' if 'REACHABLE' in connection_statuses else connection_statuses[-1] if connection_statuses else 'FAILED'
    result.http_status_code = http_statuses[-1] if http_statuses else None
    result.http_method = methods[-1] if methods else ''
    result.http_final_url = final_urls[-1] if final_urls else ''
    result.http_timing = _timing(http_samples)
    result.http_error = '; '.join(http_errors)[:1000]
    if result.https_status == 'REACHABLE':
        code = result.http_status_code
        if code is not None and 200 <= code < 400:
            result.final_status = 'REACHABLE'
            result.interpretation = f'The service responded with HTTP {code}.'
        elif code in (401, 403):
            result.final_status = 'REACHABLE_RESTRICTED'
            result.interpretation = f'The server is reachable; HTTP {code} indicates authentication or access restrictions, not a basic network failure.'
        elif code == 404:
            result.final_status = 'REACHABLE_NOT_FOUND'
            result.interpretation = 'The server is reachable; the requested resource returned HTTP 404.'
        elif code == 429:
            result.final_status = 'REACHABLE_RATE_LIMITED'
            result.interpretation = 'The server is reachable but rate-limited this request (HTTP 429).'
        elif code is not None:
            result.final_status = 'REACHABLE_HTTP_ERROR'
            result.interpretation = f'The server is reachable and returned HTTP {code}; this is an application response, not proof of network failure.'
        else:
            result.final_status = 'REACHABLE'
            result.interpretation = 'The server completed an HTTP exchange.'
    elif result.tls_status == 'CERT_ERROR' or result.https_status == 'TLS_ERROR' or (result.tls_status == 'FAILED' and result.tcp_status == 'OK'):
        result.final_status = 'TLS_ERROR'
        result.interpretation = 'DNS and TCP connectivity succeeded, but the TLS handshake or certificate validation failed.'
    elif result.tcp_status == 'TIMEOUT':
        result.final_status = 'TCP_TIMEOUT'
        result.interpretation = 'DNS succeeded, but the direct TCP connection timed out.'
    elif result.tcp_status == 'REFUSED' or result.tls_status == 'REFUSED':
        result.final_status = 'TCP_REFUSED'
        result.interpretation = 'The destination actively refused a TCP connection.'
    elif result.tls_status == 'TIMEOUT':
        result.final_status = 'TLS_TIMEOUT'
        result.interpretation = 'TCP connected, but the TLS handshake timed out.'
    elif result.https_status == 'TIMEOUT':
        result.final_status = 'HTTP_TIMEOUT'
        result.interpretation = 'The HTTP(S) request timed out after DNS resolution.'
    else:
        result.final_status = 'HTTP_FAILED'
        result.interpretation = 'DNS succeeded, but the HTTP(S) exchange did not complete. Check TCP/TLS details and endpoint-specific behavior.'
    return result
