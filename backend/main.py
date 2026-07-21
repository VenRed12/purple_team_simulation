from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import runs, analytics, mitigations

app = FastAPI(title="Attack Sim Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(runs.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(mitigations.router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok"}
