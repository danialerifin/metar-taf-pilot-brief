from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import metar, taf, risk

app = FastAPI(title="METAR/TAF Pilot Brief API", version="1.0.0")

# CORS middleware to allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(metar.router, prefix="/metar", tags=["metar"])
app.include_router(taf.router, prefix="/taf", tags=["taf"])
app.include_router(risk.router, prefix="/risk", tags=["risk"])


@app.get("/")
async def root():
    return {"message": "METAR/TAF Pilot Brief API", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}

