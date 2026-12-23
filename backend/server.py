import socket
import threading

def read_request(sock):
    data = b""
    while b"\r\n\r\n" not in data:
        part = sock.recv(4096)
        if not part:
            return None
        data += part
        if len(data) > 65536:
            return None
    head, body = data.split(b"\r\n\r\n", 1)
    length = 0
    for line in head.split(b"\r\n")[1:]:
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":", 1)[1].strip())
    while len(body) < length:
        part = sock.recv(4096)
        if not part:
            break
        body += part
    return head, body[:length]

def handle(client):
    try:
        parsed = read_request(client)
        if parsed is None:
            return
        head, body = parsed
        request_line = head.split(b"\r\n", 1)[0].decode("latin-1")
        result = (
            "Backend received: " + request_line +
            "\nBody: " + body.decode("utf-8", errors="replace")
        ).encode("utf-8")
        response = (
            b"HTTP/1.1 200 OK\r\n"
            + b"Content-Type: text/plain; charset=utf-8\r\n"
            + f"Content-Length: {len(result)}\r\n".encode()
            + b"Connection: close\r\n\r\n"
            + result
        )
        client.sendall(response)
    except Exception as exc:
        print("Backend error:", exc)
    finally:
        client.close()

def main():
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", 8081))
    server.listen(100)
    print("Backend listening on 8081")
    while True:
        client, _ = server.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()

if __name__ == "__main__":
    main()
