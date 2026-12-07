from __future__ import annotations
from dataclasses import asdict, dataclass, field
from typing import Any

@dataclass(frozen=True)
class Endpoint:
    category: str
    provider: str
    name: str
    url: str
    test_type: str = 'dns_tcp_https_tls'
    description: str = ''
    enabled: bool = True
    source: str = 'catalog'

@dataclass
class TimingStats:
    min_ms: float | None = None
    average_ms: float | None = None
    max_ms: float | None = None
    samples: int = 0

    @classmethod
    def from_samples(cls, values: list[float]) -> 'TimingStats':
        if not values:
            return cls()
        return cls(min_ms=round(min(values), 2), average_ms=round(sum(values) / len(values), 2), max_ms=round(max(values), 2), samples=len(values))

@dataclass
class DiagnosticResult:
    timestamp_utc: str
    category: str
    provider: str
    name: str
    url: str
    hostname: str
    dns_status: str = 'NOT_TESTED'
    dns_ips: list[str] = field(default_factory=list)
    dns_timing: dict[str, Any] = field(default_factory=lambda: asdict(TimingStats()))
    dns_error: str = ''
    tcp_status: str = 'NOT_TESTED'
    tcp_port: int | None = None
    tcp_timing: dict[str, Any] = field(default_factory=lambda: asdict(TimingStats()))
    tcp_error: str = ''
    tls_status: str = 'NOT_TESTED'
    tls_not_before: str = ''
    tls_not_after: str = ''
    tls_timing: dict[str, Any] = field(default_factory=lambda: asdict(TimingStats()))
    tls_error: str = ''
    https_status: str = 'NOT_TESTED'
    http_status_code: int | None = None
    http_method: str = ''
    http_final_url: str = ''
    http_timing: dict[str, Any] = field(default_factory=lambda: asdict(TimingStats()))
    http_error: str = ''
    final_status: str = 'UNKNOWN'
    interpretation: str = ''

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
