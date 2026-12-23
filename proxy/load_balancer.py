import threading

class RoundRobin:
    def __init__(self):
        self._indexes = {}
        self._lock = threading.Lock()

    def choose(self, pool_name, servers):
        if not servers:
            raise ValueError(f"Upstream pool {pool_name!r} is empty")
        with self._lock:
            index = self._indexes.get(pool_name, 0)
            selected = servers[index % len(servers)]
            self._indexes[pool_name] = (index + 1) % len(servers)
            return selected
