from fastapi import FastAPI
import json
from pathlib import Path

app = FastAPI(
    title="AGENTBRIDGE Summarization Agent",
    version="1.0.0",
)

METADATA_FILE = Path(__file__).parent / "agent.json"


@app.get("/")
async def root():
    return {
        "agent": "AGENTBRIDGE Summarization Agent",
        "status": "online",
    }


@app.get("/.well-known/agent.json")
async def agent_metadata():
    with open(METADATA_FILE, "r") as file:
        return json.load(file)
