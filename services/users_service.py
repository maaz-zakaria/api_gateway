from fastapi import FastAPI

app = FastAPI(title="Users Service")

_users = {1: "Ananya", 2: "Rahul", 3: "Meera"}


@app.get("/users")
def list_users():
    return {"users": _users}


@app.get("/users/{uid}")
def get_user(uid: int):
    return {"id": uid, "name": _users.get(uid, "unknown")}
