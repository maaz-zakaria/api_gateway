CONFIG = {
    "routes": [
        {
            "prefix": "/users",
            "upstream": "http://127.0.0.1:9001",
            "limit": {
                "strategy": "token_bucket",
                "capacity": 5,
                "refill_rate": 1.0,
            },
        },
        {
            "prefix": "/orders",
            "upstream": "http://127.0.0.1:9002",
            "limit": {
                "strategy": "sliding_window",
                "limit": 8,
                "window": 10,
            },
        },
    ],
    # api key -> client name. In production this would live in a DB.
    "api_keys": {
        "key-alpha": "team-alpha",
        "key-beta": "team-beta",
    },
    "redis_url": "redis://localhost:6379/0",
}


def match_route(path):
    for route in CONFIG["routes"]:
        if path.startswith(route["prefix"]):
            return route
    return None
