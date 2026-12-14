import asyncio, os, httpx

AGENTS = {
    "CEO": "Set the vision, scope and success criteria for the product.",
    "Product Manager": "Write user stories and a prioritized feature list.",
    "Research": "Summarize relevant technologies, competitors and risks.",
    "Architect": "Design the system architecture, modules and API contracts.",
    "Backend Developer": "Write the backend code (FastAPI) with file paths.",
    "Frontend Developer": "Write the frontend code (React + TypeScript) with file paths.",
    "Database Designer": "Design the PostgreSQL schema and migrations.",
    "Integration": "Describe how frontend, backend and database connect.",
    "QA": "Write pytest and Vitest test cases and a test plan.",
    "Security": "Review for vulnerabilities and list fixes.",
    "Documentation": "Write the README with install, usage and API docs.",
    "DevOps": "Write Dockerfile, docker-compose.yml and GitHub Actions CI.",
}
WORKFLOW = [["CEO"], ["Product Manager"], ["Research"], ["Architect"],
            ["Backend Developer", "Frontend Developer"], ["Database Designer"],
            ["Integration"], ["QA"], ["Security"], ["Documentation"], ["DevOps"]]


async def llm(system: str, user: str) -> str:
    key = os.getenv("LLM_API_KEY")
    if not key:
        return f"# {system}\n\n(offline mode: set LLM_API_KEY for real output)\n\nBrief: {user[:500]}"
    base = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(f"{base}/chat/completions",
                         headers={"Authorization": f"Bearer {key}"},
                         json={"model": os.getenv("LLM_MODEL", "gemini-2.0-flash"),
                               "messages": [{"role": "system", "content": system},
                                            {"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def run_agent(name: str, prompt: str, context: dict, emit, retries: int = 2) -> None:
    for attempt in range(retries + 1):
        await emit(name, "running", f"{name} started (attempt {attempt + 1})")
        try:
            ctx = "\n\n".join(f"## {k}\n{v}" for k, v in context.items())
            context[name] = await llm(f"You are the {name}. {AGENTS[name]}",
                                      f"Project request: {prompt}\n\n{ctx}")
            await emit(name, "done", f"{name} finished")
            return
        except Exception as exc:
            await emit(name, "failed", f"{name} error: {exc}")
    context[name] = "Agent failed after retries."


async def run_workflow(prompt: str, emit) -> dict:
    context: dict = {}
    for stage in WORKFLOW:
        await asyncio.gather(*(run_agent(a, prompt, context, emit) for a in stage))
    return context
