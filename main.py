# ============================================
# AI DevOps Health Monitor
# Main FastAPI Application
# ============================================

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import asyncio
import json
from app.metrics import get_all_metrics
from app.ai_analyzer import analyze_metrics

app = FastAPI(title="AI DevOps Monitor")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---- WebSocket Manager ----
class ConnectionManager:
    def __init__(self):
        self.active_connections = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, data: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except Exception:
                pass

manager = ConnectionManager()

# ---- Routes ----

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(
        "dashboard.html", {"request": request}
    )

@app.get("/api/metrics")
async def get_metrics():
    metrics = get_all_metrics()
    return metrics

@app.get("/api/analyze")
async def get_ai_analysis():
    metrics = get_all_metrics()
    analysis = analyze_metrics(metrics)
    return analysis

@app.get("/api/health")
async def health():
    return {"status": "online", "service": "AI DevOps Monitor"}

# ---- WebSocket for real-time updates ----
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            metrics = get_all_metrics()
            await websocket.send_json(metrics)
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        manager.disconnect(websocket)