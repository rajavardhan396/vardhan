"""AI Meeting Intelligence Agent: transcript-to-decisions and action items."""
from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
app = FastAPI(title="AI Meeting Intelligence Agent", version="1.0.0")


class MeetingRequest(BaseModel):
    meeting_title: str = Field(min_length=2, max_length=200)
    transcript: str = Field(min_length=30, max_length=30000)


class ActionItem(BaseModel):
    task: str
    owner: str = "Unassigned"
    due_date: str = "Not specified"
    priority: str = "Medium"


class MeetingAnalysis(BaseModel):
    summary: str
    decisions: list[str]
    action_items: list[ActionItem]
    risks_and_blockers: list[str]
    open_questions: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "meeting-intelligence-agent"}


@app.post("/analyze", response_model=MeetingAnalysis)
def analyze_meeting(request: MeetingRequest) -> MeetingAnalysis:
    system_prompt = """
You are an expert meeting analyst. Extract only information explicitly supported
by the transcript. Never invent names, deadlines, decisions, or commitments.
Use 'Unassigned' when an action owner is unclear and 'Not specified' when no
deadline is stated. Return valid JSON with exactly these keys:
summary (string), decisions (array of strings), action_items (array of objects
with task, owner, due_date, priority), risks_and_blockers (array of strings),
open_questions (array of strings). Priority must be High, Medium, or Low.
"""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": (
                    f"MEETING TITLE: {request.meeting_title}\n"
                    f"TRANSCRIPT:\n{request.transcript}"
                )},
            ],
        )
        raw = response.choices[0].message.content or "{}"
        data: dict[str, Any] = json.loads(raw)
        return MeetingAnalysis.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(502, f"Could not validate structured meeting output: {exc}") from exc
    except Exception as exc:
        raise HTTPException(502, f"LLM request failed: {exc}") from exc
