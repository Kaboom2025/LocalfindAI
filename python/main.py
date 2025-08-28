import os
import time
import json
from typing import Dict, Any, Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
import uvicorn
from pathlib import Path

from routes import register_routes

load_dotenv('.env.local')

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start_time = time.time()
    path = request.url.path
    captured_json_response = None
    
    response = await call_next(request)
    
    duration = int((time.time() - start_time) * 1000)
    
    if path.startswith("/api"):
        log_line = f"{request.method} {path} {response.status_code} in {duration}ms"
        
        if len(log_line) > 80:
            log_line = log_line[:79] + "…"
            
        print(log_line)
    
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    status_code = getattr(exc, 'status_code', 500)
    message = str(exc) if str(exc) else "Internal Server Error"
    
    return JSONResponse(
        status_code=status_code,
        content={"message": message}
    )

async def setup_vite_dev():
    # In development, we'll rely on the npm dev script to handle Vite
    pass

def serve_static():
    # Mount static files for production
    if os.path.exists("../client/dist"):
        app.mount("/", StaticFiles(directory="../client/dist", html=True), name="static")

# Register API routes
register_routes(app)

# Setup static serving
if os.getenv("NODE_ENV") == "development":
    setup_vite_dev()
else:
    serve_static()

if __name__ == "__main__":
    # Get port from environment
    port = int(os.getenv("PORT", "3001"))
    
    # Check if we're running under debugger
    import sys
    is_debugging = hasattr(sys, 'gettrace') and sys.gettrace() is not None
    debug_mode = os.getenv("DEBUG_MODE", "false").lower() == "true"
    
    print(f"serving on port {port}")
    
    if is_debugging or debug_mode:
        print("Running in debug mode - reload disabled")
        uvicorn.run(app, host="0.0.0.0", port=port, reload=False, log_level="debug")
    else:
        # Use import string for reload to work properly
        uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True, log_level="debug")