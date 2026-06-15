import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.testclient import TestClient

import gateway.app as gw
from services.users_service import app as users_app
from services.orders_service import app as orders_app

users_client = TestClient(users_app)
orders_client = TestClient(orders_app)


class FakeResp:
    def __init__(self, r):
        self.content = r.content
        self.status_code = r.status_code
        self.headers = r.headers


async def fake_request(method, url, content=None, params=None):
    path = url.replace("http://127.0.0.1:9001", "").replace("http://127.0.0.1:9002", "")
    if "9001" in url:
        r = users_client.request(method, path, params=params)
    else:
        r = orders_client.request(method, path, params=params)
    return FakeResp(r)


gw._http.request = fake_request
c = TestClient(gw.app)

print("1. health:", c.get("/health").json())
print("2. no key:", c.get("/users").status_code, "(expect 401)")
print("3. valid /users:", c.get("/users", headers={"X-API-Key": "key-alpha"}).json())
print("4. valid /orders:", c.get("/orders", headers={"X-API-Key": "key-alpha"}).json())

print("5. rate limit /users (token bucket capacity=5):")
for i in range(1, 9):
    r = c.get("/users", headers={"X-API-Key": "key-beta"})
    rem = r.headers.get("X-RateLimit-Remaining", "-")
    print(f"   req {i}: HTTP {r.status_code}  remaining={rem}")

print("6. metrics:", c.get("/metrics").json())
