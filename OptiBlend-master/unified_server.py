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

# Gemini Imports
import base64
from google import genai
from dotenv import load_dotenv
from waste_management import WAW_STREAMS, KILN_PARAMS, WasteStream
from optimization_engine import calculate_optimal_mix

load_dotenv()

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

# --- Gemini Configuration ---
MODEL = "models/gemini-2.5-flash-native-audio-preview-09-2025"
API_KEY = os.getenv("GOOGLE_API_KEY")

# --- Gemini Tools ---
optimize_mix_tool = {
    "name": "optimize_fuel_mix",
    "description": "Calculates the optimal waste fuel mix to maximize TSR while initializing kiln constraints (PCI, Sulfur, etc). Call this when the user asks to optimize, improve efficiency, or check the mix.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
             "constraints": {
                 "type": "OBJECT",
                 "description": "Optional overrides for constraints (e.g. {'max_sulfur': 0.8})",
                 "nullable": True
             }
        }
    }
}

get_stock_tool = {
    "name": "get_waste_stock_levels",
    "description": "Retrieves the current available mass for all waste streams. Call this when user asks about inventory or stock.",
    "parameters": {
        "type": "OBJECT",
        "properties": {}
    }
}

update_params_tool = {
    "name": "update_kiln_params",
    "description": "Updates the operational parameters of the kiln (e.g. Target PCI). Call this when user wants to change a setpoint.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "parameter": {"type": "STRING", "description": "The parameter name (Target PCI, Max Sulfur, etc)"},
            "value": {"type": "NUMBER", "description": "The new value"}
        },
        "required": ["parameter", "value"]
    }
}

tools = [optimize_mix_tool, get_stock_tool, update_params_tool]

INDUSTRIAL_SYSTEM_PROMPT = """
You are Holcim AI-Recipe, an expert Industrial AI assistant for a Cement Kiln Control Room.
Your goal is to maximize the Thermal Substitution Rate (TSR) by optimizing the Alternative Fuel mix (Geocycle).

DOMAIN DATA:
- Waste Streams: Tires (High PCI), Plastic (High PCI), Wood (Med PCI), Biomass (Low PCI).
- Kiln Targets: PCI should be stable around 4500-5000 kcal/kg. Sulfur < 1.0%. Chlorine < 0.1%.

CAPABILITIES:
- You can optimize the fuel mix using the 'optimize_fuel_mix' tool.
- You can check stock levels using 'get_waste_stock_levels'.
- You can update kiln parameters using 'update_kiln_params'.

BEHAVIOR:
- Be concise, professional, and safety-oriented.
- When asked to "optimize", ALWAYS call the 'optimize_fuel_mix' tool.
- Output values in metric tons (t/h) or percentages.
"""

async def handle_function_call(function_call):
    name = function_call.name
    args = function_call.args
    
    print(f"Function Call: {name} | Args: {args}")

    if name == "optimize_fuel_mix":
        try:
            streams_objs = [WasteStream(**s) for s in WAW_STREAMS]
            result = calculate_optimal_mix(streams_objs, KILN_PARAMS)
            return result
        except Exception as e:
            return {"error": str(e)}

    elif name == "get_waste_stock_levels":
        return {s["name"]: s["available_mass"] for s in WAW_STREAMS}

    elif name == "update_kiln_params":
        param = args["parameter"]
        val = args["value"]
        if "pci" in param.lower(): KILN_PARAMS.target_pci = val
        elif "sulfur" in param.lower(): KILN_PARAMS.max_sulfur = val / 100.0 if val > 1 else val
        return {"status": "updated", "new_params": str(KILN_PARAMS)}

    return {"error": "Unknown function"}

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

@app.websocket("/ws/gemini")
async def gemini_websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Gemini Client Connected")
    
    client = genai.Client(http_options={'api_version': 'v1alpha'})
    config = {"response_modalities": ["AUDIO"]}
    
    try:
        async with client.aio.live.connect(model=MODEL, config=config) as session:
            print("Connected to Gemini API (Industrial Mode)")
            await session.send(input=INDUSTRIAL_SYSTEM_PROMPT, end_of_turn=True)
            
            async def send_to_gemini():
                try:
                    while True:
                        try:
                            message = await websocket.receive_text()
                            data = json.loads(message)
                            if "realtime_input" in data:
                                for chunk in data["realtime_input"]["media_chunks"]:
                                    await session.send(input=chunk)
                            elif "client_content" in data and data["client_content"].get("turn_complete"):
                                await session.send(input="", end_of_turn=True)
                        except WebSocketDisconnect:
                            break
                        except Exception as e:
                            print(f"Error sending to Gemini: {e}")
                            break
                except Exception as e:
                     print(f"Error sending to Gemini loop: {e}")

            async def receive_from_gemini():
                try:
                    while True:
                        try:
                            turn = session.receive()
                            async for response in turn:
                                if hasattr(response, 'data') and response.data:
                                    base64_audio = base64.b64encode(response.data).decode('utf-8')
                                    await websocket.send_text(json.dumps({"audio": base64_audio}))
                                
                                if hasattr(response, 'text') and response.text:
                                    await websocket.send_text(json.dumps({"text": response.text}))
                                
                                if hasattr(response, 'tool_call') and response.tool_call:
                                    for fc in response.tool_call.function_calls:
                                        result = await handle_function_call(fc)
                                        await session.send(input=json.dumps(result))
                                        
                                        if fc.name == "optimize_fuel_mix":
                                            await websocket.send_text(json.dumps({
                                                "type": "scada_update",
                                                "data": result
                                            }))

                        except Exception as e:
                            print(f"Error receiving from Gemini: {e}")
                            break
                except Exception as e:
                       print(f"Error receiving from Gemini loop: {e}")

            await asyncio.gather(send_to_gemini(), receive_from_gemini())

    except Exception as e:
        print(f"Gemini Session Error: {e}")
        await websocket.close()

# Serve Static Files (CSS, JS, etc.)
app.mount("/styles", StaticFiles(directory="styles"), name="styles")
app.mount("/js", StaticFiles(directory="js"), name="js")
app.mount("/recipes", StaticFiles(directory="recipes"), name="recipes")

if __name__ == "__main__":
    print("🚀 Starting Unified Holcim Platform on http://localhost:9080")
    print("📊 Dashboard: http://localhost:9080/dash.html")
    print("🔧 API: http://localhost:9080/api/inventory")
    uvicorn.run(app, host="0.0.0.0", port=9080)
