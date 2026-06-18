from fastapi import FastAPI, WebSocket, HTTPException, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import uvicorn
import json
import asyncio
import os
from datetime import datetime

# Import Internal Modules
from inventory_manager import InventoryManager
from advanced_optimizer import WasteMixOptimizer

app = FastAPI(title="Holcim AI-Recipe Unified Platform")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core Systems
inventory_mgr = InventoryManager()
optimizer = WasteMixOptimizer()

# State
latest_telemetry = {
    "timestamp": None,
    "vision_data": {},
    "status": "Waiting for Signal..."
}

# --- Data Models ---
class TelemetryInput(BaseModel):
    timestamp: float
    vision_data: Dict[str, float] # Class -> % or t/h

class InventoryUpdate(BaseModel):
    adjustments: Dict[str, float]

class OptimizationRequest(BaseModel):
    waste_data: List[Dict]
    constraints: Dict

class Mission(BaseModel):
    id: int
    title: str
    status: str  # Pending, In Progress, Completed
    priority: str # High, Medium, Low
    description: str

# Mock Database
missions_db = [
    Mission(id=1, title="Optimisation du Four 4", status="In Progress", priority="High", description="Réduire la consommation de coke de 5%."),
    Mission(id=2, title="Maintenance Broyeur", status="Pending", priority="Medium", description="Vérification des galets."),
    Mission(id=3, title="Audit Environnemental", status="Completed", priority="Low", description="Préparation pour la certification ISO.")
]

# --- WebSocket Manager ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# --- API Endpoints ---

@app.get("/")
def read_root():
    return FileResponse('index.html')

@app.get("/dash.html")
def get_dash():
    return FileResponse('dash.html')

@app.get("/dashboard.html")
def get_dashboard():
    return FileResponse('dashboard.html')

@app.get("/create-account.html")
def get_create_account():
    return FileResponse('create-account.html')

@app.get("/index.html")
def get_index():
    return FileResponse('index.html')

@app.get("/optimization_lab.html")
def get_lab():
    return FileResponse('optimization_lab.html')

@app.get("/logo-OptiBlend.png")
async def get_logo():
    if os.path.exists("logo-OptiBlend.png"):
        return FileResponse("logo-OptiBlend.png")
    return {"error": "Logo not found"}

@app.get("/favicon.ico")
async def get_favicon():
    if os.path.exists("logo-OptiBlend.png"):
        return FileResponse("logo-OptiBlend.png")
    return {"error": "Favicon not found"}

# 1. Telemetry / IoT Endpoint
@app.post("/api/telemetry")
async def receive_telemetry(data: TelemetryInput):
    global latest_telemetry
    latest_telemetry = {
        "timestamp": data.timestamp,
        "vision_data": data.vision_data,
        "status": "Online"
    }
    # Broadcast to Frontend via WebSocket
    await manager.broadcast({
        "type": "telemetry_update",
        "data": latest_telemetry
    })
    return {"status": "ok"}

# 2. Inventory API
@app.get("/api/inventory")
def get_inventory():
    return inventory_mgr.get_stock()

@app.post("/api/inventory/update")
def update_inventory(update: InventoryUpdate):
    inventory_mgr.update_stock(update.adjustments)
    # Broadcast update
    return inventory_mgr.get_stock()

# 3. Optimization API (Lab Logic)
@app.post("/api/optimize")
def solve_optimization(request: OptimizationRequest):
    # This endpoint is flexible: accepts explicit waste_data for simulation (Lab Mode)
    # OR uses current stock if waste_data empty (Operational Mode - TODO if needed)
    
    try:
        result = optimizer.solve_optimal_mix(request.waste_data, request.constraints)
        return {
            "status": result.status,
            "objective_value": result.objective_value,
            "mix": result.mix,
            "details": result.details
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 4. Mission API
@app.get("/api/missions", response_model=List[Mission])
def get_missions():
    return missions_db

@app.post("/api/missions", response_model=Mission)
def add_mission(mission: Mission):
    missions_db.append(mission)
    return mission

# 5. Real-time Socket
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text() # Keep alive check
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# 6. Gemini Live WebSocket
@app.websocket("/ws/gemini")
async def gemini_websocket(websocket: WebSocket):
    await websocket.accept()
    print("🎤 Gemini Live session started")
    try:
        while True:
            data = await websocket.receive_json()
            
            # Handle setup message
            if "setup" in data:
                print("📋 Gemini setup received:", data["setup"].get("model", "unknown"))
                await websocket.send_json({"status": "connected", "message": "Gemini Live ready"})
            
            # Handle audio input
            elif "realtime_input" in data:
                # For now, just acknowledge audio received
                # Full Gemini integration would process this through Gemini API
                print("🎵 Audio chunk received")
                # TODO: Forward to Gemini API and return response
            
            # Handle text messages
            elif "text" in data:
                print("💬 Text received:", data["text"])
                # Echo back for testing
                await websocket.send_json({"text": f"Reçu: {data['text']}"})
                
    except WebSocketDisconnect:
        print("🔌 Gemini Live session ended")
    except Exception as e:
        print(f"❌ Gemini WebSocket error: {e}")

# Serve Static Files (CSS, JS, etc.)
app.mount("/styles", StaticFiles(directory="styles"), name="styles")
app.mount("/js", StaticFiles(directory="js"), name="js")
app.mount("/recipes", StaticFiles(directory="recipes"), name="recipes")

if __name__ == "__main__":
    print("🚀 Starting Unified Holcim Platform on http://localhost:9080")
    print("📊 Dashboard: http://localhost:9080/dash.html")
    print("🔧 API: http://localhost:9080/api/inventory")
    uvicorn.run(app, host="0.0.0.0", port=9080)
