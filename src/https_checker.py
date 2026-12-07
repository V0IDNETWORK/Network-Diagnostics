from __future__ import annotations
import http.client
import socket
import ssl
import time
from urllib.parse import urlsplit
USER_AGENT = 'Network-Diagnostics/4.0 (+https://github.com/V0IDNETWORK)'

class _PinnedHTTPConnection(http.client.HTTPConnection):

    def __init__(self, host: str, port: int, address: str, family: int, timeout: float):
        super().__init__(host, port=port, timeout=timeout)
        self._address = address
        self._family = family

    def connect(self) -> None:
        sock = socket.socket(self._family, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        try:
            sock.connect((self._address, self.port))
        except Exception:
            sock.close()
            raise
        self.sock = sock

class _PinnedHTTPSConnection(http.client.HTTPSConnection):

    def __init__(self, host: str, port: int, address: str, family: int, timeout: float):
        super().__init__(host, port=port, timeout=timeout, context=ssl.create_default_context())
        self._address = address
        self._family = family

    def connect(self) -> None:
        raw = socket.socket(self._family, socket.SOCK_STREAM)
        raw.settimeout(self.timeout)
        try:
            raw.connect((self._address, self.port))
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def _connection(host: str, port: int, address: tuple[int, str], scheme: str, timeout: float):
    family, ip = address
    if scheme == 'https':
        return _PinnedHTTPSConnection(host, port, ip, family, timeout)
    return _PinnedHTTPConnection(host, port, ip, family, timeout)

def check_http(url: str, addresses: list[tuple[int, str]], timeout: float) -> tuple[str, int | None, str, str, float | None, str]:
    parsed = urlsplit(url)
    host = parsed.hostname or ''
    scheme = parsed.scheme.lower()
    port = parsed.port if parsed.port is not None else 443 if scheme == 'https' else 80
    path = parsed.path or '/'
    if parsed.query:
        path += '?' + parsed.query
    errors: list[str] = []
    elapsed_total = 0.0
    for address in addresses:
        start = time.perf_counter()
        connection = None
        try:
            connection = _connection(host, port, address, scheme, timeout)
            connection.request('HEAD', path, headers={'User-Agent': USER_AGENT, 'Accept': '*/*'})
            response = connection.getresponse()
            head_status = response.status
            try:
                connection.close()
            except OSError:
                pass
            if head_status not in (405, 501):
                elapsed_total += (time.perf_counter() - start) * 1000
                return ('REACHABLE', head_status, 'HEAD', url, elapsed_total, '')
            get_connection = None
            try:
                get_connection = _connection(host, port, address, scheme, timeout)
                get_connection.request('GET', path, headers={'User-Agent': USER_AGENT, 'Accept': '*/*', 'Range': 'bytes=0-1023'})
                get_response = get_connection.getresponse()
                get_status = get_response.status
                body_warning = ''
                try:
                    get_response.read(1024)
                except (OSError, http.client.HTTPException) as exc:
                    body_warning = f' Response body was not fully read: {exc}'
                elapsed_total += (time.perf_counter() - start) * 1000
                return ('REACHABLE', get_status, 'GET', url, elapsed_total, body_warning[:500])
            except ssl.SSLError as exc:
                warning = f'HEAD returned HTTP {head_status}; ranged GET fallback failed at TLS: {exc}'
            except (socket.timeout, TimeoutError) as exc:
                warning = f"HEAD returned HTTP {head_status}; ranged GET fallback timed out: {exc or 'timeout'}"
            except (OSError, http.client.HTTPException) as exc:
                warning = f'HEAD returned HTTP {head_status}; ranged GET fallback failed: {exc}'
            finally:
                if get_connection is not None:
                    try:
                        get_connection.close()
                    except OSError:
                        pass
            elapsed_total += (time.perf_counter() - start) * 1000
            return ('REACHABLE', head_status, 'HEAD', url, elapsed_total, warning[:1000])
        except ssl.SSLCertVerificationError as exc:
            errors.append(f'TLS certificate verification failed: {exc}')
        except ssl.SSLError as exc:
            errors.append(f'TLS error: {exc}')
        except (socket.timeout, TimeoutError) as exc:
            errors.append(f"Connection timed out: {exc or 'timeout'}")
        except (OSError, http.client.HTTPException) as exc:
            errors.append(f'HTTP connection failed: {exc}')
        finally:
            if connection is not None:
                try:
                    connection.close()
                except OSError:
                    pass
        elapsed_total += (time.perf_counter() - start) * 1000
    joined = '; '.join(errors)[:1000]
    status = 'TLS_ERROR' if any(('TLS' in item for item in errors)) else 'TIMEOUT' if any(('timed out' in item for item in errors)) else 'FAILED'
    return (status, None, '', '', elapsed_total if addresses else None, joined)
