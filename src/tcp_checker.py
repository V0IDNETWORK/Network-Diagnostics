from __future__ import annotations
import socket
import time

def check_tcp(addresses: list[tuple[int, str]], port: int, timeout: float) -> tuple[str, float | None, str]:
    errors: list[str] = []
    elapsed_total = 0.0
    for family, address in addresses:
        start = time.perf_counter()
        sock = socket.socket(family, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            sock.connect((address, port))
            elapsed_total += (time.perf_counter() - start) * 1000
            return ('OK', elapsed_total, '')
        except ConnectionRefusedError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            errors.append(f'{address}: connection refused ({exc})')
        except (socket.timeout, TimeoutError):
            elapsed_total += (time.perf_counter() - start) * 1000
            errors.append(f'{address}: connection timed out')
        except OSError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            errors.append(f'{address}: {exc}')
        finally:
            sock.close()
    if any(('timed out' in item for item in errors)):
        status = 'TIMEOUT'
    elif any(('connection refused' in item for item in errors)):
        status = 'REFUSED'
    else:
        status = 'FAILED'
    return (status, elapsed_total if addresses else None, '; '.join(errors)[:1000])
