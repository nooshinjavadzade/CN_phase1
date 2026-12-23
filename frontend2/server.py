import socket
import threading
import html

FRONTEND_NAME = "FRONTEND 2"
PORT = 3000

def read_request(sock):
    data = b""
    while b"\r\n\r\n" not in data:
        part = sock.recv(4096)
        if not part:
            return None
        data += part
        if len(data) > 65536:
            raise ValueError("Headers too large")
    head, body = data.split(b"\r\n\r\n", 1)
    length = 0
    for line in head.split(b"\r\n")[1:]:
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":", 1)[1].strip())
    while len(body) < length:
        part = sock.recv(4096)
        if not part:
            raise ValueError("Incomplete body")
        body += part
    return head, body[:length]

def handle(client):
    try:
        parsed = read_request(client)
        if parsed is None:
            return
        head, body = parsed
        first = head.split(b"\r\n", 1)[0]
        # Diagnostic code: uncomment to display headers received from the proxy.
        # received_headers = html.escape(
        #     head.split(b"\r\n", 1)[1].decode("latin-1")
        # )
        # Forward the original method, path and body to the shared backend.
        request = (
            first + b"\r\n"
            + b"Host: backend:8081\r\n"
            + b"Content-Length: " + str(len(body)).encode() + b"\r\n"
            + b"Connection: close\r\n\r\n"
            + body
        )
        with socket.create_connection(("backend", 8081), timeout=5) as backend:
            backend.sendall(request)
            backend_response = b""
            while True:
                part = backend.recv(4096)
                if not part:
                    break
                backend_response += part
        backend_body = backend_response.split(b"\r\n\r\n", 1)[-1]
        backend_text = html.escape(backend_body.decode("utf-8", errors="replace"))
        page = (
            "<!doctype html><html><body>"
            f"<h1>{FRONTEND_NAME}</h1>"
            f"<p>Served by {FRONTEND_NAME}</p>"
            f"<pre>{backend_text}</pre>"
            # Diagnostic code: uncomment to display received request headers.
            #f"<h2>Received Headers</h2><pre>{received_headers}</pre>"
            "</body></html>"
        ).encode("utf-8")
        response = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/html; charset=utf-8\r\n"
            + f"Content-Length: {len(page)}\r\n".encode()
            + b"Connection: close\r\n"
            + b"X-Test: frontend-secret\r\n"
            + b"Connection: close, X-Test\r\n\r\n"
            + page
        )
        client.sendall(response)
    except Exception as exc:
        print(FRONTEND_NAME, "error:", exc)
        try:
            client.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
        except OSError:
            pass
    finally:
        client.close()

def main():
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", PORT))
    server.listen(100)
    print(FRONTEND_NAME, "listening on", PORT)
    while True:
        client, _ = server.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()

if __name__ == "__main__":
    main()
