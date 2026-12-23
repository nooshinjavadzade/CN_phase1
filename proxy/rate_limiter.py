import threading
import time

class FixedWindowRateLimiter:
    def __init__(self, max_requests, window_seconds):
        self.max_requests = int(max_requests)
        self.window_seconds = int(window_seconds)
        self._windows = {}
        self._lock = threading.Lock()

    def allow(self, client_ip):
        now_window = int(time.time() // self.window_seconds)
        with self._lock:
            window, count = self._windows.get(client_ip, (now_window, 0))
            if window != now_window:
                window, count = now_window, 0
            if count >= self.max_requests:
                self._windows[client_ip] = (window, count)
                return False
            self._windows[client_ip] = (window, count + 1)
            return True
