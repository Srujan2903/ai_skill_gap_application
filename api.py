from fastapi import FastAPI
from database import verify_user, add_user

app = FastAPI()

@app.post("/signup")
def signup(user: dict):
    if add_user(user["username"], user["password"]):
        return {"status": "success"}
    return {"status": "error", "message": "User exists"}

@app.post("/login")
def login(user: dict):
    if verify_user(user["username"], user["password"]):
        return {"status": "success"}
    return {"status": "invalid"}