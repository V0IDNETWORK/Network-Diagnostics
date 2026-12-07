from __future__ import annotations
import json
import urllib.error
import urllib.request
from typing import Any
IP_INFO_URL = 'https://ipwho.is/'
USER_AGENT = 'Network-Diagnostics/4.0 (+https://github.com/V0IDNETWORK)'

def lookup_public_ip(timeout: float=5.0) -> tuple[dict[str, Any] | None, str | None]:
    request = urllib.request.Request(IP_INFO_URL, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(64 * 1024).decode('utf-8'))
        if not isinstance(payload, dict) or payload.get('success') is False:
            reason = payload.get('message', 'Provider reported an unsuccessful lookup') if isinstance(payload, dict) else 'Invalid provider response'
            return (None, str(reason))
        connection = payload.get('connection') or {}
        if not isinstance(connection, dict):
            connection = {}
        timezone = payload.get('timezone') or {}
        if not isinstance(timezone, dict):
            timezone = {}
        data = {'Public IP': payload.get('ip'), 'IP version': payload.get('type'), 'Country': payload.get('country'), 'Region / State': payload.get('region'), 'Approximate city': payload.get('city'), 'ISP': connection.get('isp'), 'Organization': connection.get('org'), 'ASN': connection.get('asn'), 'Approximate latitude': payload.get('latitude') if payload.get('latitude') is not None else None, 'Approximate longitude': payload.get('longitude') if payload.get('longitude') is not None else None, 'Time zone': timezone.get('id'), 'Postal code': payload.get('postal')}
        return ({key: value for key, value in data.items() if value not in (None, '')}, None)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, UnicodeDecodeError, AttributeError) as exc:
        return (None, f'IP lookup failed: {exc}')
