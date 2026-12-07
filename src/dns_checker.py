from __future__ import annotations
import socket
import time
from dataclasses import dataclass
from .safety import UnsafeTargetError, resolve_target

@dataclass
class DNSCheck:
    status: str
    addresses: list[tuple[int, str]]
    elapsed_ms: float | None
    error: str = ''

def check_dns(host: str, port: int, family: int=socket.AF_UNSPEC, allow_private: bool=False) -> DNSCheck:
    start = time.perf_counter()
    try:
        addresses = resolve_target(host, port, family=family, allow_private=allow_private)
        return DNSCheck('OK', addresses, (time.perf_counter() - start) * 1000)
    except UnsafeTargetError as exc:
        return DNSCheck('BLOCKED', [], (time.perf_counter() - start) * 1000, str(exc))
    except (socket.timeout, TimeoutError) as exc:
        return DNSCheck('TIMEOUT', [], (time.perf_counter() - start) * 1000, f'DNS lookup timed out: {exc}')
    except socket.gaierror as exc:
        status = 'TIMEOUT' if exc.errno == getattr(socket, 'EAI_AGAIN', object()) else 'FAILED'
        label = 'DNS lookup temporarily failed or timed out' if status == 'TIMEOUT' else 'DNS resolution failed'
        return DNSCheck(status, [], (time.perf_counter() - start) * 1000, f'{label}: {exc}')
    except OSError as exc:
        return DNSCheck('FAILED', [], (time.perf_counter() - start) * 1000, f'DNS system error: {exc}')
