from fastapi import FastAPI

app = FastAPI(title="Orders Service")

_orders = [
    {"id": 101, "item": "books ", "qty": 2},
    {"id": 102, "item": "pens", "qty": 1},
]


@app.get("/orders")
def list_orders():
    return {"orders": _orders}
