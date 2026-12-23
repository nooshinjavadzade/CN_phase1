import socket
import threading
import uuid
import os
from config_loader import load_config
from http_parser import read_request, parse_head
from http_encoder import encode_request, encode_response
from route_matcher import match_route
from load_balancer import RoundRobin
from rate_limiter import FixedWindowRateLimiter
from logger import get_logger
from response_relay import relay_response

CONFIG = load_config()
LOG = get_logger()
RR = RoundRobin()
LIMITER = FixedWindowRateLimiter(
    CONFIG["rate_limit"]["max_requests"],
    CONFIG["rate_limit"]["window_seconds"]
)

def send_error(client, status, reason, message=b""):
    body = message or reason.encode()
    response = (
        f"HTTP/1.1 {status} {reason}\r\n".encode()
        + f"Content-Length: {len(body)}\r\n".encode()
        + b"Content-Type: text/plain; charset=utf-8\r\n"
        + b"Connection: close\r\n\r\n"
        + body
    )
    try:
        client.sendall(response)
    except OSError:
        pass

def choose_upstream(route):
    servers = CONFIG["upstreams"][route["upstream"]]
    if route.get("load_balancer") == "round_robin":
        return RR.choose(route["upstream"], servers)
    return servers[0]

def handle_http(client, address):
    request_id = str(uuid.uuid4())
    client_ip = address[0]
    upstream = None
    try:
        if not LIMITER.allow(client_ip):
            LOG.warning("request_id=%s client=%s status=429", request_id, client_ip)
            send_error(client, 429, "Too Many Requests", b"Rate limit exceeded")
            return

        raw_request = read_request(client)
        method, target, version, headers, body = parse_head(raw_request)
        host = headers.get("host", "")
        route = match_route(host, target, CONFIG["routes"])
        if route is None:
            LOG.info("request_id=%s client=%s host=%s path=%s status=404",
                     request_id, client_ip, host, target)
            send_error(client, 404, "Not Found", b"No route matched")
            return

        upstream = choose_upstream(route)
        LOG.info("request_id=%s client=%s method=%s host=%s path=%s upstream=%s event=forward",
                 request_id, client_ip, method, host, target,
                 f'{upstream["host"]}:{upstream["port"]}')

        forwarded = encode_request(
            method, target, version, headers, body,
            upstream_host=f'{upstream["host"]}:{upstream["port"]}',
            client_ip=client_ip
        )

        try:
            with socket.create_connection(
                (upstream["host"], int(upstream["port"])), timeout=8
            ) as backend:
                backend.settimeout(30)
                backend.sendall(forwarded)
                relay_response(backend, client, encode_response)
        except (OSError, TimeoutError) as exc:
            LOG.exception("request_id=%s upstream_error=%s", request_id, exc)
            send_error(client, 502, "Bad Gateway", b"Upstream server unavailable")

    except (ValueError, UnicodeError) as exc:
        LOG.warning("request_id=%s client=%s bad_request=%s", request_id, client_ip, exc)
        send_error(client, 400, "Bad Request", b"Malformed HTTP request")
    except (ConnectionError, OSError) as exc:
        LOG.warning("request_id=%s client=%s connection_error=%s", request_id, client_ip, exc)
    except Exception:
        LOG.exception("request_id=%s unexpected_error", request_id)
        send_error(client, 502, "Bad Gateway", b"Proxy processing error")
    finally:
        LOG.info("request_id=%s client=%s upstream=%s event=finished",
                 request_id, client_ip,
                 f'{upstream["host"]}:{upstream["port"]}' if upstream else "-")
        try:
            client.close()
        except OSError:
            pass

def handle_ssh(client, address):
    connection_id = str(uuid.uuid4())
    target = CONFIG["upstreams"]["ssh_server"][0]
    LOG.info("connection_id=%s client=%s event=ssh_connect target=%s:%s",
             connection_id, address[0], target["host"], target["port"])
    try:
        remote = socket.create_connection((target["host"], int(target["port"])), timeout=8)
    except OSError as exc:
        LOG.error("connection_id=%s ssh_upstream_error=%s", connection_id, exc)
        client.close()
        return

    try:
        remote.settimeout(None)
        client.settimeout(None)
        sockets = [client, remote]
        while True:
            import select
            readable, _, exceptional = select.select(sockets, [], sockets)
            if exceptional:
                break
            for source in readable:
                destination = remote if source is client else client
                data = source.recv(65536)
                if not data:
                    return
                destination.sendall(data)
    except OSError as exc:
        LOG.info("connection_id=%s ssh_closed=%s", connection_id, exc)
    finally:
        client.close()
        remote.close()
        LOG.info("connection_id=%s event=ssh_finished", connection_id)

def start_listener(address, handler, label):
    host, port = address.rsplit(":", 1)
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind((host, int(port)))
    listener.listen(128)
    LOG.info("%s listener started on %s:%s", label, host, port)
    while True:
        client, peer = listener.accept()
        threading.Thread(target=handler, args=(client, peer), daemon=True).start()

if __name__ == "__main__":
    threading.Thread(
        target=start_listener,
        args=(CONFIG["listeners"]["ssh"], handle_ssh, "SSH"),
        daemon=True
    ).start()
    start_listener(CONFIG["listeners"]["http"], handle_http, "HTTP")
