
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import json
from pathlib import Path

app = FastAPI(
    title="AGENTBRIDGE Research Agent",
    version="1.0.0",
)

METADATA_FILE = Path(__file__).parent / "agent.json"


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=500)


class ResearchResponse(BaseModel):
    agent: str
    topic: str
    research: str
    status: str


@app.get("/")
async def root():
    return {
        "agent": "AGENTBRIDGE Research Agent",
        "status": "online",
    }


@app.get("/.well-known/agent.json")
async def agent_metadata():
    with open(METADATA_FILE, "r") as file:
        return json.load(file)


@app.post("/tasks/research", response_model=ResearchResponse)
async def research_task(request: ResearchRequest):
    topic = request.topic.strip()

    if not topic:
        raise HTTPException(status_code=400, detail="Topic cannot be empty.")

    return ResearchResponse(
        agent="AGENTBRIDGE Research Agent",
        topic=topic,
        research=(
            f"Demo research material about {topic}. "
            f"This output demonstrates the Research Agent task interface. "
            f"It is sample content, not independently verified research."
        ),
        status="completed",
    )

