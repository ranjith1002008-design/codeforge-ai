# CodeForge AI
Turn one prompt into a complete application using autonomous AI agents.

## Run
    docker compose up
Open http://localhost:8000. Optionally set `LLM_API_KEY` (Gemini or any OpenAI-compatible API; override `LLM_BASE_URL`, `LLM_MODEL`). Without a key it runs in offline demo mode.

## Features in this build
12 agents, staged workflow with parallel Backend/Frontend, retry on failure, live SSE logs, project history, ZIP download.

## API
POST /api/projects, GET /api/projects, GET /api/workflow, GET /api/projects/{id}/events, GET /api/projects/{id}/download
