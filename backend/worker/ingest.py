import json
import os
import random
import time

import redis

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
if not os.path.exists("/.dockerenv") and "://redis:" in REDIS_URL:
    REDIS_URL = REDIS_URL.replace("://redis:", "://localhost:")

SYMBOLS = ["RELIANCE.NS", "TCS.NS", "INFY.NS"]

r = redis.from_url(REDIS_URL)


def get_simulated_price(symbol: str, base: float) -> float:
    """Simulate a live tick for now — a real feed comes in Day 5."""
    return round(base * (1 + random.uniform(-0.002, 0.002)), 2)


if __name__ == "__main__":
    bases = {"RELIANCE.NS": 2500.0, "TCS.NS": 3800.0, "INFY.NS": 1500.0}
    print("Starting ingestion worker...")
    while True:
        for symbol in SYMBOLS:
            price = get_simulated_price(symbol, bases[symbol])
            bases[symbol] = price
            message = json.dumps({"symbol": symbol, "price": price, "ts": time.time()})
            r.publish("prices", message)
            r.set(f"latest:{symbol}", message)
            print(f"Published {symbol}: {price}")
        time.sleep(1)
