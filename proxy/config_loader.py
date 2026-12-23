import json
from pathlib import Path

CONFIG_PATH = Path("/app/config/config.json")

def load_config():
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        config = json.load(f)

    for name in ("http", "ssh"):
        if name not in config.get("listeners", {}):
            raise ValueError(f"Missing listener: {name}")

    for route in config.get("routes", []):
        if route["upstream"] not in config["upstreams"]:
            raise ValueError(f'Unknown upstream: {route["upstream"]}')

    return config
