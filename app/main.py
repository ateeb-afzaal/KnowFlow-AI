from fastapi import FastAPI

from app.modules.workspaces.router import router as workspace_router
from app.modules.users.router import router as users_router

app = FastAPI()


@app.get("/")
def home():
    return {
        "message": "Welcome to KnowFlow AI",
        "status": "running"
    }


app.include_router(workspace_router)
app.include_router(users_router)