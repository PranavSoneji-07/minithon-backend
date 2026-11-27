from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as simulation_router

app = FastAPI(title="Deterministic Flow Engine API")

# Enable CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(simulation_router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Flow Engine is running. Visit /docs for the interactive API documentation."}
