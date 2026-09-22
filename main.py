from fastapi import FastAPI

from lifepilot.api.health import router as health_router

app = FastAPI(title="LifePilot")
app.include_router(health_router)
