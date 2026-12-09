# AI Meeting Intelligence Agent

An LLM-powered meeting workflow that converts raw meeting transcripts into structured minutes, decisions, action items, owners, due dates and open questions.

## Workflow
1. Submit a transcript to the API.
2. The LLM extracts decisions, risks, action items and follow-up questions into a validated JSON structure.
3. The API returns a structured meeting record suitable for a project tracker or dashboard.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add OPENAI_API_KEY to .env
uvicorn app:app --reload
```

Open http://127.0.0.1:8000/docs and use `POST /analyze`.

## Main module
- `app.py` — transcript processing, structured LLM extraction, validation and FastAPI endpoints.

## Example request
```json
{"meeting_title":"Sprint planning","transcript":"Maya will prepare the API tests by Friday. The team agreed to release the beta next week..."}
```

## Limitations
The model may misattribute speakers or dates if the transcript is unclear. Treat extracted tasks as drafts and require human review before assigning work or changing external systems. This demo does not automatically send emails or create tasks.
