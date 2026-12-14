import asyncio, io, json, uuid, zipfile
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse, Response
from pydantic import BaseModel
from .agents import run_workflow, WORKFLOW

app = FastAPI(title="CodeForge AI")
OUT = Path("generated_projects")
PROJECTS: dict[str, dict] = {}


class NewProject(BaseModel):
    prompt: str


async def execute(pid: str, prompt: str) -> None:
    p = PROJECTS[pid]

    async def emit(agent, status, msg):
        p["events"].append({"agent": agent, "status": status, "message": msg})

    ctx = await run_workflow(prompt, emit)
    folder = OUT / pid
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in ctx.items():
        (folder / f"{name.lower().replace(' ', '_')}.md").write_text(text)
    p["events"].append({"agent": "Packaging", "status": "done", "message": "Project packaged"})
    p["done"] = True


@app.post("/api/projects")
async def create(body: NewProject):
    pid = uuid.uuid4().hex[:8]
    PROJECTS[pid] = {"prompt": body.prompt, "events": [], "done": False}
    asyncio.create_task(execute(pid, body.prompt))
    return {"id": pid}


@app.get("/api/projects")
async def history():
    return [{"id": k, "prompt": v["prompt"], "done": v["done"]} for k, v in PROJECTS.items()]


@app.get("/api/workflow")
async def workflow():
    return WORKFLOW


@app.get("/api/projects/{pid}/events")
async def events(pid: str):
    if pid not in PROJECTS:
        raise HTTPException(404, "Unknown project")

    async def stream():
        sent = 0
        while True:
            evs = PROJECTS[pid]["events"]
            while sent < len(evs):
                yield f"data: {json.dumps(evs[sent])}\n\n"
                sent += 1
            if PROJECTS[pid]["done"] and sent >= len(evs):
                yield "event: end\ndata: {}\n\n"
                return
            await asyncio.sleep(0.3)

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/projects/{pid}/download")
async def download(pid: str):
    folder = OUT / pid
    if not folder.exists():
        raise HTTPException(404, "Project not ready")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in folder.glob("*"):
            z.write(f, f.name)
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f"attachment; filename={pid}.zip"})


@app.get("/")
async def index():
    return FileResponse("static/index.html")
