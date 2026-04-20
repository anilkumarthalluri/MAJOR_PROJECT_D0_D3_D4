Run locally

1) Create venv (already created as .venv) and install requirements:
   - Windows PowerShell:
     .\.venv\Scripts\Activate.ps1
     pip install -r backend/requirements.txt

2) Start API:
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

3) Test endpoints:
   GET http://localhost:8000/health
   POST http://localhost:8000/api/navigation/route

Body example:
{
  "origin": {"lat": 12.9716, "lon": 77.5946},
  "destination": {"lat": 12.9352, "lon": 77.6245},
  "preference": "eco"
}

WebSocket example (send a single text frame):
 ws://localhost:8000/api/navigation/ws/guidance
 user123,12.9716,77.5946,12.9352,77.6245


