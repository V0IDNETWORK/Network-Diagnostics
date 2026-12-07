from __future__ import annotations
import ipaddress
import socket
from urllib.parse import parse_qsl, urlparse

class UnsafeTargetError(ValueError):
    pass

def parse_target_url(url: str) -> tuple[str, int, str]:
    if not isinstance(url, str) or not url.strip() or len(url) > 2048:
        raise UnsafeTargetError('URL is empty or too long')
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in {'http', 'https'}:
        raise UnsafeTargetError('Only http:// and https:// URLs are supported')
    if not parsed.hostname:
        raise UnsafeTargetError('URL must include a hostname')
    if parsed.username is not None or parsed.password is not None:
        raise UnsafeTargetError('URLs containing credentials are not allowed')
    if parsed.fragment:
        raise UnsafeTargetError('URL fragments are not sent to servers and are not accepted')
    sensitive_query_names = {'access_token', 'access-token', 'refresh_token', 'refresh-token', 'token', 'api_key', 'api-key', 'apikey', 'x-api-key', 'key', 'client_secret', 'client-secret', 'password', 'passwd', 'secret', 'secret_key', 'secret-key', 'authorization', 'credential', 'signature', 'sig', 'x-amz-signature', 'x-amz-credential', 'x-amz-security-token', 'x-goog-signature', 'x-goog-credential', 'x-goog-algorithm', 'x-goog-date', 'x-goog-signedheaders', 'x-auth-token', 'x-access-token', 'jwt', 'auth'}
    if any((key.strip().lower() in sensitive_query_names for key, _ in parse_qsl(parsed.query, keep_blank_values=True))):
        raise UnsafeTargetError('URLs containing common authentication or secret query parameters are not allowed')
    try:
        port = parsed.port if parsed.port is not None else 443 if parsed.scheme.lower() == 'https' else 80
    except ValueError as exc:
        raise UnsafeTargetError(f'Invalid URL port: {exc}') from exc
    if not 1 <= port <= 65535:
        raise UnsafeTargetError('Port must be between 1 and 65535')
    return (parsed.hostname.rstrip('.'), port, parsed.scheme.lower())
_LOCAL_NETWORKS = tuple((ipaddress.ip_network(item) for item in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8', '169.254.0.0/16', 'fc00::/7', '::1/128', 'fe80::/10')))

def _address_is_allowed(value: str, allow_private: bool) -> bool:
    try:
        address = ipaddress.ip_address(value.split('%', 1)[0])
    except ValueError as exc:
        raise UnsafeTargetError(f'Resolver returned an invalid IP address: {value}') from exc
    if address.is_multicast or address.is_unspecified or address.is_reserved:
        return False
    if address.is_global:
        return True
    return allow_private and any((address.version == network.version and address in network for network in _LOCAL_NETWORKS))

def resolve_target(host: str, port: int, family: int=socket.AF_UNSPEC, allow_private: bool=False) -> list[tuple[int, str]]:
    try:
        try:
            literal = ipaddress.ip_address(host.split('%', 1)[0])
            records = [(socket.AF_INET6 if literal.version == 6 else socket.AF_INET, str(literal))]
        except ValueError:
            raw = socket.getaddrinfo(host, port, family=family, type=socket.SOCK_STREAM)
            records = [(item[0], item[4][0].split('%', 1)[0]) for item in raw]
    except socket.gaierror:
        raise
    unique: list[tuple[int, str]] = []
    seen: set[tuple[int, str]] = set()
    for af, address in records:
        if family not in (socket.AF_UNSPEC, af):
            continue
        key = (af, address)
        if key in seen:
            continue
        seen.add(key)
        if not _address_is_allowed(address, allow_private):
            raise UnsafeTargetError(f'Target resolves to a non-public address ({address}). Use --allow-private only for intentional local testing.')
        unique.append(key)
    if not unique:
        raise socket.gaierror('No addresses matched the requested IP family')
    return unique[:8]

def validate_catalog_endpoint(url: str) -> tuple[str, int, str]:
    host, port, scheme = parse_target_url(url)
    return (host, port, scheme)
