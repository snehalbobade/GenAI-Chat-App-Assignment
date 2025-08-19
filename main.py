from fastapi import FastAPI
from router import session

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Welcome to the Chat Application API"}

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(session.router)
