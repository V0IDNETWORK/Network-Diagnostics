from __future__ import annotations
import socket
import ssl
import time

def check_tls(host: str, addresses: list[tuple[int, str]], port: int, timeout: float) -> tuple[str, str, str, float | None, str]:
    context = ssl.create_default_context()
    errors: list[str] = []
    saw_timeout = False
    saw_refused = False
    elapsed_total = 0.0
    for family, address in addresses:
        raw = socket.socket(family, socket.SOCK_STREAM)
        raw.settimeout(timeout)
        start = time.perf_counter()
        wrapped = None
        try:
            raw.connect((address, port))
            wrapped = context.wrap_socket(raw, server_hostname=host)
            cert = wrapped.getpeercert() or {}
            elapsed_total += (time.perf_counter() - start) * 1000
            return ('OK', str(cert.get('notBefore', '')), str(cert.get('notAfter', '')), elapsed_total, '')
        except ssl.SSLCertVerificationError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            return ('CERT_ERROR', '', '', elapsed_total, str(exc)[:1000])
        except ssl.SSLError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            errors.append(f'TLS handshake failed: {exc}')
        except (socket.timeout, TimeoutError) as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            saw_timeout = True
            errors.append(f"TLS handshake timed out: {exc or 'timeout'}")
        except ConnectionRefusedError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            saw_refused = True
            errors.append(f'TLS TCP connection refused: {exc}')
        except OSError as exc:
            elapsed_total += (time.perf_counter() - start) * 1000
            errors.append(f'TLS connection failed: {exc}')
        finally:
            try:
                if wrapped is not None:
                    wrapped.close()
                else:
                    raw.close()
            except OSError:
                pass
    if saw_timeout and (not saw_refused) and errors and all(('timed out' in item.lower() for item in errors)):
        status = 'TIMEOUT'
    elif saw_refused and errors and all(('refused' in item.lower() for item in errors)):
        status = 'REFUSED'
    else:
        status = 'FAILED'
    return (status, '', '', elapsed_total if addresses else None, '; '.join(errors)[:1000])
