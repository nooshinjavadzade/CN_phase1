MAX_HEADER_BYTES = 65536
MAX_BODY_BYTES = 10 * 1024 * 1024

def _recv_until(sock, marker, limit):
    data = bytearray()
    while marker not in data:
        chunk = sock.recv(4096)
        if not chunk:
            raise ValueError("Connection closed before HTTP headers completed")
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError("HTTP headers too large")
    return bytes(data)

def _take_line(sock, buffer):
    while b"\r\n" not in buffer:
        part = sock.recv(4096)
        if not part:
            raise ValueError("Incomplete chunked body")
        buffer.extend(part)
        if len(buffer) > MAX_BODY_BYTES:
            raise ValueError("Chunked body too large")
    line, rest = bytes(buffer).split(b"\r\n", 1)
    buffer[:] = rest
    return line

def _take_bytes(sock, buffer, count):
    while len(buffer) < count:
        part = sock.recv(min(4096, count - len(buffer)))
        if not part:
            raise ValueError("Incomplete chunk")
        buffer.extend(part)
    result = bytes(buffer[:count])
    del buffer[:count]
    return result

def _read_chunked(sock, initial):
    buffer = bytearray(initial)
    decoded = bytearray()
    total = 0
    while True:
        line = _take_line(sock, buffer)
        try:
            size = int(line.split(b";", 1)[0].strip(), 16)
        except ValueError as exc:
            raise ValueError("Invalid chunk size") from exc
        if size < 0:
            raise ValueError("Invalid negative chunk size")
        if size == 0:
            # Consume optional trailer fields and the terminating empty line.
            while True:
                trailer = _take_line(sock, buffer)
                if trailer == b"":
                    return bytes(decoded)
        total += size
        if total > MAX_BODY_BYTES:
            raise ValueError("Chunked body too large")
        decoded.extend(_take_bytes(sock, buffer, size))
        if _take_bytes(sock, buffer, 2) != b"\r\n":
            raise ValueError("Malformed chunk terminator")

def read_request(sock):
    data = _recv_until(sock, b"\r\n\r\n", MAX_HEADER_BYTES)
    head, body = data.split(b"\r\n\r\n", 1)
    lines = head.split(b"\r\n")
    headers = parse_headers(lines[1:])
    transfer = headers.get("transfer-encoding", "").lower()
    if "chunked" in transfer:
        body = _read_chunked(sock, body)
    else:
        length = int(headers.get("content-length", "0") or "0")
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Invalid or excessive Content-Length")
        while len(body) < length:
            part = sock.recv(min(4096, length - len(body)))
            if not part:
                raise ValueError("Incomplete request body")
            body += part
        body = body[:length]
    return head + b"\r\n\r\n" + body

def parse_headers(lines):
    headers = {}
    for line in lines:
        if not line:
            continue
        if b":" not in line:
            raise ValueError("Malformed header line")
        name, value = line.split(b":", 1)
        key = name.decode("ascii").strip().lower()
        val = value.decode("latin-1").strip()
        if not key:
            raise ValueError("Empty header name")
        if key in headers:
            headers[key] += ", " + val
        else:
            headers[key] = val
    return headers

def parse_head(raw):
    head, body = raw.split(b"\r\n\r\n", 1)
    lines = head.split(b"\r\n")
    try:
        method, target, version = lines[0].decode("ascii").split(" ", 2)
    except Exception as exc:
        raise ValueError("Invalid request line") from exc
    return method, target, version, parse_headers(lines[1:]), body
