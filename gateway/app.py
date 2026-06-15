"""
The API gateway itself.

Responsibilities:
  1. authenticate the caller via an X-API-Key header
  2. find which upstream service the path belongs to
  3. apply that route's rate limit (per client)
  4. forward the request and stream back the response
  5. keep simple counters for a /metrics endpoint

Run with:  uvicorn gateway.app:app --port 8080
"""

import time
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, HTMLResponse

from .config import CONFIG, match_route
from .store import make_store
from .limiter import build_limiter

app = FastAPI(title="API Gateway")

store, backend_name = make_store(CONFIG["redis_url"])

# one limiter object per route, built once at startup
_limiters = {}
for r in CONFIG["routes"]:
    _limiters[r["prefix"]] = build_limiter(store, r["limit"])

# basic in-process metrics
_metrics = {
    "total": 0,
    "allowed": 0,
    "throttled": 0,
    "rejected_auth": 0,
    "per_client": {},
}

_http = httpx.AsyncClient(timeout=10.0)


def _auth(request):
    key = request.headers.get("x-api-key")
    if not key:
        return None
    return CONFIG["api_keys"].get(key)


@app.get("/metrics")
async def metrics():
    data = dict(_metrics)
    data["limiter_backend"] = backend_name
    return JSONResponse(data)


@app.get("/health")
async def health():
    return {"status": "ok", "backend": backend_name}


@app.api_route("/{full_path:path}",
               methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(full_path: str, request: Request):
    _metrics["total"] += 1
    path = "/" + full_path

    client = _auth(request)
    if client is None:
        _metrics["rejected_auth"] += 1
        return JSONResponse({"error": "invalid or missing api key"},
                            status_code=401)

    route = match_route(path)
    if route is None:
        return JSONResponse({"error": "no route for " + path},
                            status_code=404)

    limiter = _limiters[route["prefix"]]
    # rate limit is tracked per (client, route) so one team hitting
    # /users doesn't eat into another team's /orders budget
    bucket_id = client + ":" + route["prefix"]
    ok, remaining = limiter.allow(bucket_id)

    _metrics["per_client"].setdefault(client, 0)
    _metrics["per_client"][client] += 1

    if not ok:
        _metrics["throttled"] += 1
        return JSONResponse(
            {"error": "rate limit exceeded", "route": route["prefix"]},
            status_code=429,
            headers={"Retry-After": "1", "X-RateLimit-Remaining": "0"},
        )

    _metrics["allowed"] += 1

    # forward to upstream
    target = route["upstream"] + path
    body = await request.body()
    try:
        upstream = await _http.request(
            request.method,
            target,
            content=body,
            params=dict(request.query_params),
        )
    except httpx.ConnectError:
        return JSONResponse({"error": "upstream unavailable"},
                            status_code=502)

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type"),
        headers={"X-RateLimit-Remaining": str(remaining)},
    )


@app.on_event("shutdown")
async def _close():
    await _http.aclose()
