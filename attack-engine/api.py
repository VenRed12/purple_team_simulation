"""
api.py

Thin FastAPI wrapper that lets the backend container trigger a campaign run
via HTTP POST /trigger. Runs main.py as a background asyncio subprocess so
the HTTP response returns immediately and the run happens asynchronously.

This endpoint is on `attacknet` (internal Docker network, no internet
exposure) and is not published to the host.
"""

import asyncio
import os
from fastapi import FastAPI

app = FastAPI(title="Attack Engine Trigger API")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/trigger")
async def trigger():
    asyncio.create_task(_run_campaign())
    return {"status": "triggered"}


async def _run_campaign():
    env = {**os.environ}
    proc = await asyncio.create_subprocess_exec(
        "python", "main.py",
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    print(f"[attack-engine] done (exit {proc.returncode}):\n{stdout.decode()}", flush=True)
