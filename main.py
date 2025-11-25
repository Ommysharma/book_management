import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from IntegrationCore.Database import engine
from APIROUTER import Authentication,Books
from Infrastructure.DatabaseModels import  Base

# Load environment variables
load_dotenv()


# --- Application Startup/Shutdown Lifespan ---


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Application startup: Initializing database...")

    try:
        # Create all tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        print("Database initialized successfully.")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")

    yield  # App runs

    print("Application shutdown.")


# --- FastAPI App Initialization ---

app = FastAPI(
    title="Intelligent Book Management System (BMS)",
    description="A modular, scalable RESTful API for managing books, reviews, and AI-powered summaries/recommendations.",
    version="1.0.0",
    lifespan=lifespan  # Attach the startup/shutdown handler
)

# --- CORS Configuration (Optional but helpful for development) ---
origins = ["*"]  # Be more restrictive in production

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Include Routers ---
app.include_router(Authentication.router, prefix="/api/v1")
app.include_router(Books.router, prefix="/api/v1")


# --- Root Endpoint ---
@app.get("/api/v1/", tags=["Root"])
def read_root():
    """Simple health check endpoint."""
    return {"message": "Welcome to the Intelligent Book Management System API. Access /docs for Swagger UI."}

# The app is now ready to be run by uvicorn
# uvicorn main:app --reload

if __name__ == "__main__":
        uvicorn.run(app, host="127.0.0.1", port=8000)