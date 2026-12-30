
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import json
from pathlib import Path

app = FastAPI(
    title="AGENTBRIDGE Summarization Agent",
    version="1.0.0",
)

METADATA_FILE = Path(__file__).parent / "agent.json"


class SummarizationRequest(BaseModel):
    text: str = Field(min_length=3, max_length=10000)


class SummarizationResponse(BaseModel):
    agent: str
    summary: str
    status: str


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


@app.post("/tasks/summarize", response_model=SummarizationResponse)
async def summarize_task(request: SummarizationRequest):
    text = request.text.strip()

    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    sentences = [
        sentence.strip()
        for sentence in text.split(".")
        if sentence.strip()
    ]

    summary = ". ".join(sentences[:2])

    if summary:
        summary += "."

    return SummarizationResponse(
        agent="AGENTBRIDGE Summarization Agent",
        summary=summary,
        status="completed",
    )
