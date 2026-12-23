def match_route(host, target, routes):
    hostname = (host or "").strip().lower()
    if hostname.startswith("[") and "]" in hostname:
        hostname = hostname[1:hostname.index("]")]
    elif hostname.count(":") == 1:
        hostname = hostname.rsplit(":", 1)[0]

    path = target.split("?", 1)[0]
    matches = []
    for route in routes:
        if route["domain"].lower() != hostname:
            continue
        prefix = route["path"]
        if path == prefix or prefix == "/" or path.startswith(prefix.rstrip("/") + "/"):
            matches.append(route)
    return max(matches, key=lambda item: len(item["path"]), default=None)
