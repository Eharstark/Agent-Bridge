from fastapi import FastAPI
from backend.api.routes.health import router as health_router
from backend.api.routes.discovery import router as discovery_router
from backend.api.routes.compatibility import router as compatibility_router

app = FastAPI(
    title="Agent-Bridge API",
    description="The Trust & Interoperability Layer for the Open Agentic Web",
    version="0.1.0"
)

app.include_router(health_router)
app.include_router(discovery_router)
app.include_router(compatibility_router)

@app.get("/")
async def root():
    return {
        "name": "Agent-Bridge",
        "version": "0.1.0",
        "status": "operational"
    }
