from http_parser import parse_headers, MAX_HEADER_BYTES

def _read_head(sock):
    data = bytearray()
    while b"\r\n\r\n" not in data:
        part = sock.recv(4096)
        if not part:
            raise ConnectionError("Upstream closed before response headers")
        data.extend(part)
        if len(data) > MAX_HEADER_BYTES:
            raise ValueError("Upstream response headers too large")
    head, remainder = bytes(data).split(b"\r\n\r\n", 1)
    return head, bytearray(remainder)

def _take_line(sock, buffer):
    while b"\r\n" not in buffer:
        part = sock.recv(4096)
        if not part:
            raise ConnectionError("Incomplete chunked response")
        buffer.extend(part)
    line, rest = bytes(buffer).split(b"\r\n", 1)
    buffer[:] = rest
    return line

def _take_bytes(sock, buffer, count):
    while len(buffer) < count:
        part = sock.recv(min(65536, count - len(buffer)))
        if not part:
            raise ConnectionError("Incomplete chunked response")
        buffer.extend(part)
    result = bytes(buffer[:count])
    del buffer[:count]
    return result

def _relay_chunked(upstream, client, buffer):
    while True:
        line = _take_line(upstream, buffer)
        try:
            size = int(line.split(b";", 1)[0].strip(), 16)
        except ValueError as exc:
            raise ValueError("Invalid upstream chunk size") from exc
        if size == 0:
            # Consume trailers; no body bytes remain after the final empty line.
            while _take_line(upstream, buffer) != b"":
                pass
            return
        chunk = _take_bytes(upstream, buffer, size)
        if _take_bytes(upstream, buffer, 2) != b"\r\n":
            raise ValueError("Malformed upstream chunk terminator")
        client.sendall(chunk)

def relay_response(upstream, client, encoder):
    head, remainder = _read_head(upstream)
    lines = head.split(b"\r\n")
    status_line = lines[0].decode("latin-1")
    headers = parse_headers(lines[1:])
    client.sendall(encoder(status_line, headers))

    if "content-length" in headers:
        remaining = int(headers["content-length"])
        if remaining < 0:
            raise ValueError("Invalid response Content-Length")
        if remainder:
            chunk = bytes(remainder[:remaining])
            client.sendall(chunk)
            remaining -= len(chunk)
        while remaining:
            chunk = upstream.recv(min(65536, remaining))
            if not chunk:
                raise ConnectionError("Incomplete upstream response body")
            client.sendall(chunk)
            remaining -= len(chunk)
        return

    if "chunked" in headers.get("transfer-encoding", "").lower():
        _relay_chunked(upstream, client, remainder)
        return

    if remainder:
        client.sendall(remainder)
    while True:
        chunk = upstream.recv(65536)
        if not chunk:
            break
        client.sendall(chunk)
