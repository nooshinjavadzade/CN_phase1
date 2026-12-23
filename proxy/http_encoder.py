def connection_tokens(headers):
    return {
        token.strip().lower()
        for token in headers.get("connection", "").split(",")
        if token.strip()
    }

def _filtered(headers):
    # RFC 9110 section 7.6.1: Connection nominates additional
    # hop-by-hop fields; remove those fields as well.
    hop_by_hop = {
        "connection", "keep-alive", "proxy-authenticate",
        "proxy-authorization", "te", "trailer",
        "transfer-encoding", "upgrade"
    }
    hop_by_hop |= connection_tokens(headers)
    return {
        name: value for name, value in headers.items()
        if name.lower() not in hop_by_hop
    }

def encode_request(method, target, version, headers, body, upstream_host, client_ip):
    clean = _filtered(headers)
    clean["host"] = upstream_host
    previous = clean.get("x-forwarded-for")
    clean["x-forwarded-for"] = f"{previous}, {client_ip}" if previous else client_ip
    clean["via"] = "1.1 reverse-proxy"
    clean["connection"] = "close"
    clean["content-length"] = str(len(body))
    lines = [f"{method} {target} {version}"]
    lines += [f"{k}: {v}" for k, v in clean.items()]
    return "\r\n".join(lines).encode("latin-1") + b"\r\n\r\n" + body

def encode_response(status_line, headers):
    clean = _filtered(headers)
    clean["connection"] = "close"
    lines = [status_line] + [f"{k}: {v}" for k, v in clean.items()]
    return "\r\n".join(lines).encode("latin-1") + b"\r\n\r\n"
