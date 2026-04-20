AI agents for personalised voice assisted navigation and emission reduction

Backend: FastAPI (Python)
Frontend: HTML/JS (Leaflet map, Web Speech API)

Prereqs
- Python 3.12+
- Node not required (no build step) — simple static frontend

Setup
1) Create and activate venv (already created by scaffold):
   - Windows PowerShell:
     .\.venv\Scripts\Activate.ps1
2) Install backend deps:
     pip install -r backend/requirements.txt

Run
- API server:
     uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
- Frontend: open frontend/index.html in a browser (or serve statically)

API
- GET /health
- POST /api/navigation/route
  body:
  {
    "origin": {"lat": 12.9716, "lon": 77.5946},
    "destination": {"lat": 12.9352, "lon": 77.6245},
    "preference": "eco"
  }

WebSocket
- ws://localhost:8000/api/navigation/ws/guidance
  Send: user123,12.9716,77.5946,12.9352,77.6245

Notes
- Routing is a straight-line demo with estimated emissions. Replace with real routing/traffic APIs as needed.
- Voice uses browser SpeechRecognition (Chrome) and speechSynthesis.


