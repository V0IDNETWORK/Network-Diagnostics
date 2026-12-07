from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .models import Endpoint
from .safety import UnsafeTargetError, validate_catalog_endpoint
DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / 'config' / 'endpoints.json'

class CatalogError(ValueError):
    pass

def load_catalog(path: str | Path=DEFAULT_CATALOG) -> list[Endpoint]:
    try:
        payload: Any = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise CatalogError(f'Could not read endpoint catalog {path}: {exc}') from exc
    if not isinstance(payload, dict) or not isinstance(payload.get('endpoints'), list):
        raise CatalogError("Catalog must be an object containing an 'endpoints' array")
    endpoints: list[Endpoint] = []
    seen_urls: set[str] = set()
    for index, item in enumerate(payload['endpoints'], start=1):
        if not isinstance(item, dict):
            continue
        required = ('category', 'provider', 'name', 'url')
        if any((not isinstance(item.get(key), str) or not item[key].strip() for key in required)):
            continue
        if item.get('enabled', True) is not True:
            continue
        url = item['url'].strip()
        if url in seen_urls:
            continue
        try:
            validate_catalog_endpoint(url)
        except UnsafeTargetError as exc:
            raise CatalogError(f"Unsafe URL in catalog entry #{index} ({item.get('name')}): {exc}") from exc
        endpoints.append(Endpoint(category=item['category'].strip(), provider=item['provider'].strip(), name=item['name'].strip(), url=url, test_type=str(item.get('test_type', 'dns_tcp_https_tls')), description=str(item.get('description', '')), enabled=True, source='catalog'))
        seen_urls.add(url)
    return endpoints

def available_categories(endpoints: list[Endpoint]) -> list[str]:
    return sorted({endpoint.category for endpoint in endpoints})
