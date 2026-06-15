# Distributed Rate-Limited API Gateway

This is a lightweight API gateway built with **FastAPI**. It sits between clients and backend services, checks API keys, applies rate limits, and then forwards valid requests to the correct service.

The project is intentionally small and easy to understand, but it still covers the core ideas used in real API gateways.

## What This Project Does

In a microservices setup, many services usually sit behind one common entry point. Instead of adding authentication and rate limiting separately inside every service, this gateway handles those responsibilities in one place.

It supports:

* API key based authentication
* Routing requests to different backend services
* Per-client rate limiting
* Redis-based shared counters
* In-memory fallback when Redis is not available
* Basic health and metrics endpoints

## How It Works

A client sends a request to the gateway with an API key.

The gateway then:

1. Checks whether the API key is valid
2. Finds the correct backend service based on the URL path
3. Applies the configured rate limit
4. Forwards the request to the backend service
5. Returns the backend response to the client

```text
Client ── X-API-Key ──▶ Gateway (:8080)
                           │
                           ├── Authentication
                           ├── Route matching
                           ├── Rate limiting
                           │
                           ├──▶ Users service  (:9001)
                           └──▶ Orders service (:9002)

Rate-limit counters are stored in Redis.
If Redis is not available, local memory is used as a fallback.
```

## Rate Limiting Strategies

This gateway supports two rate-limiting methods.

### 1. Token Bucket

This method allows short bursts of requests.

Each client gets a fixed number of tokens. Every request uses one token, and tokens are added back over time.

This is useful when you want to allow temporary spikes without blocking users too quickly.

### 2. Sliding Window

This method is stricter.

It checks how many requests were made in the last few seconds and blocks requests if the limit is crossed.

This is useful when you want smoother and more controlled traffic.

## Features

* API key authentication using the `X-API-Key` header
* Prefix-based routing to backend services
* Token bucket rate limiting
* Sliding window rate limiting
* Redis support for shared rate-limit counters
* Automatic in-memory fallback when Redis is unavailable
* Separate limits per client and per route
* `/health` endpoint
* `/metrics` endpoint

## Project Structure

```text
gateway/
  app.py        FastAPI gateway app, routing, auth, proxy, metrics
  limiter.py    Token bucket, sliding window, and memory store
  store.py      Redis-backed store with memory fallback
  config.py     Routes, API keys, and Redis configuration

services/
  users_service.py     Dummy users backend service
  orders_service.py    Dummy orders backend service

tests/
  test_limiter.py      Unit tests for rate limiting

demo_run.py            In-process end-to-end demo
```

## Running Locally

Install dependencies:

```bash
pip install fastapi uvicorn redis httpx
```

Set the Python path:

```bash
export PYTHONPATH=$(pwd)
```

Start the demo backend services:

```bash
uvicorn services.users_service:app --port 9001
```

In another terminal:

```bash
uvicorn services.orders_service:app --port 9002
```

Start the gateway:

```bash
uvicorn gateway.app:app --port 8080
```

## Example Requests

Request without an API key:

```bash
curl -i localhost:8080/users
```

This should return:

```text
401 Unauthorized
```

Request with a valid API key:

```bash
curl -H "X-API-Key: key-alpha" localhost:8080/users
```

Test rate limiting on `/users`:

```bash
for i in $(seq 1 8); do
  curl -s -o /dev/null -w "%{http_code}\n" \
       -H "X-API-Key: key-beta" localhost:8080/users
done
```

After the allowed number of requests, the gateway should return:

```text
429 Too Many Requests
```

## Running Tests

```bash
pytest tests/ -v
```

## Notes

This project is meant to be simple and easy to understand. It is useful for learning how an API gateway works, especially authentication, routing, and rate limiting.

Possible future improvements:

* Store API keys in a database instead of a static dictionary
* Add request timeouts per route
* Add circuit breaker support for failing services
* Export metrics in Prometheus format
* Use Redis Lua scripts for safer token bucket updates under high traffic

**Author:** Mohammad Maaz Zakaria | BCA, Amity University Online
