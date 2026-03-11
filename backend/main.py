from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import generate_assignment, training
import os

app = FastAPI(title="too-lazy-to-write-inator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(generate_assignment.router, tags=["assignment"])
app.include_router(training.router, prefix="/train", tags=["training"])

# Ensure output directories exist
os.makedirs("outputs/pdfs", exist_ok=True)
os.makedirs("outputs/pages", exist_ok=True)
os.makedirs("outputs/training", exist_ok=True)

@app.get("/")
async def root():
    return {"message": "Welcome to too-lazy-to-write-inator API"}
