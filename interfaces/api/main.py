"""DDAgent FastAPI service."""

from __future__ import annotations

import json
import uuid
from typing import Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from loguru import logger
from pydantic import BaseModel, Field

from config.settings import settings
from core.agent import get_agent
from core.agent_hub import get_hub_manager
from tools import register_all_tools


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID")
    stream: bool = Field(False, description="Whether to stream response")


class ChatResponse(BaseModel):
    message: str = Field(..., description="Assistant response")
    session_id: str = Field(..., description="Session ID")
    success: bool = Field(True, description="Request status")


class HubRunRequest(BaseModel):
    agent_id: str = Field(..., description="Agent profile ID")
    operation_id: str = Field(..., description="Operation ID")
    message: str = Field(..., description="User input")
    session_id: Optional[str] = Field(None, description="Optional session ID")


class HubRunResponse(BaseModel):
    run_id: str
    session_id: str
    agent_id: str
    operation_id: str
    output: str
    success: bool
    error: Optional[str] = None


class ToolInfo(BaseModel):
    name: str
    description: str
    input_schema: dict


class ToolsResponse(BaseModel):
    tools: list[ToolInfo]
    count: int


class StatusResponse(BaseModel):
    status: str
    model: str
    model_available: bool
    tools_count: int
    active_sessions: int


class SessionInfo(BaseModel):
    session_id: str
    message_count: int
    tool_calls_count: int
    created_at: str
    updated_at: str


class SessionsResponse(BaseModel):
    sessions: list[SessionInfo]
    count: int


app = FastAPI(title="DDAgent API", description="Personal agent API service", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)


async def verify_api_key(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security),
) -> Optional[str]:
    if not settings.api_key:
        return None

    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing API key")

    if credentials.credentials != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return credentials.credentials


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("DDAgent API starting")
    register_all_tools()
    get_agent()
    get_hub_manager()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("DDAgent API stopping")
    from core.agent import reset_agent

    reset_agent()


@app.get("/", response_model=dict)
async def root() -> dict:
    return {"name": "DDAgent API", "version": "0.2.0", "docs": "/docs", "hub": "/hub"}


@app.get("/health")
async def health_check() -> dict:
    from models.ollama_client import get_ollama_client

    client = get_ollama_client()
    return {"status": "healthy", "ollama_available": client.is_available()}


@app.get("/status", response_model=StatusResponse)
async def get_status() -> StatusResponse:
    agent = get_agent()
    status = agent.get_status()

    return StatusResponse(
        status="running",
        model=status["model"],
        model_available=status["model_available"],
        tools_count=len(status["tools"]),
        active_sessions=status["active_sessions"],
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, api_key: Optional[str] = Depends(verify_api_key)) -> ChatResponse:
    del api_key
    try:
        agent = get_agent()
        resolved_session_id = request.session_id or str(uuid.uuid4())
        response = agent.run(
            input_text=request.message,
            session_id=resolved_session_id,
            stream=request.stream,
        )

        if not isinstance(response, str):
            response = "Streaming response requested. Please use /chat/stream."

        return ChatResponse(message=response, session_id=resolved_session_id, success=True)
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest, api_key: Optional[str] = Depends(verify_api_key)):
    del api_key
    agent = get_agent()
    resolved_session_id = request.session_id or str(uuid.uuid4())

    async def generate():
        try:
            for chunk in agent.run_stream(input_text=request.message, session_id=resolved_session_id):
                data = {"chunk": chunk, "session_id": resolved_session_id}
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as exc:
            error_data = {"error": str(exc), "session_id": resolved_session_id}
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/tools", response_model=ToolsResponse)
async def list_tools(api_key: Optional[str] = Depends(verify_api_key)) -> ToolsResponse:
    del api_key
    from tools.base import ToolRegistry

    tools = [
        ToolInfo(name=tool.name, description=tool.description, input_schema=tool.get_schema())
        for tool in ToolRegistry.list_tools()
    ]
    return ToolsResponse(tools=tools, count=len(tools))


@app.get("/sessions", response_model=SessionsResponse)
async def list_sessions(api_key: Optional[str] = Depends(verify_api_key)) -> SessionsResponse:
    del api_key
    agent = get_agent()

    sessions = [
        SessionInfo(
            session_id=session_id,
            message_count=len(state.messages),
            tool_calls_count=len(state.tool_calls),
            created_at=state.created_at.isoformat(),
            updated_at=state.updated_at.isoformat(),
        )
        for session_id, state in agent.sessions.items()
    ]

    return SessionsResponse(sessions=sessions, count=len(sessions))


@app.get("/sessions/{session_id}")
async def get_session(session_id: str, api_key: Optional[str] = Depends(verify_api_key)):
    del api_key
    agent = get_agent()
    state = agent.get_session(session_id)

    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": state.session_id,
        "messages": [
            {"role": m.role, "content": m.content, "timestamp": m.timestamp.isoformat()}
            for m in state.messages
        ],
        "tool_calls": [
            {
                "name": tc.name,
                "arguments": tc.arguments,
                "result": tc.result,
                "error": tc.error,
            }
            for tc in state.tool_calls
        ],
        "created_at": state.created_at.isoformat(),
        "updated_at": state.updated_at.isoformat(),
    }


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str, api_key: Optional[str] = Depends(verify_api_key)) -> dict:
    del api_key
    agent = get_agent()

    if not agent.clear_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    return {"message": f"Session {session_id} deleted"}


@app.post("/sessions/clear")
async def clear_sessions(api_key: Optional[str] = Depends(verify_api_key)) -> dict:
    del api_key
    agent = get_agent()
    agent.clear_all_sessions()
    return {"message": "All sessions cleared"}


@app.get("/hub", response_class=HTMLResponse)
async def hub_page() -> str:
    return """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DDAgent Hub</title>
  <style>
    body { font-family: 'Segoe UI', 'PingFang SC', sans-serif; background: #f2f5f9; margin: 0; }
    .wrap { max-width: 920px; margin: 40px auto; background: #fff; border-radius: 14px; padding: 24px; box-shadow: 0 10px 30px rgba(0,0,0,.08); }
    h1 { margin-top: 0; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    label { font-size: 13px; color: #445; display: block; margin-bottom: 6px; }
    select, textarea, input, button { width: 100%; border: 1px solid #ccd5e1; border-radius: 8px; padding: 10px; box-sizing: border-box; }
    textarea { min-height: 110px; resize: vertical; }
    button { background: #1463ff; color: #fff; border: none; cursor: pointer; font-weight: 600; }
    button:hover { background: #0f53d6; }
    .hint { color: #667; font-size: 13px; margin-top: 8px; }
    pre { background: #0f172a; color: #e2e8f0; padding: 12px; border-radius: 8px; white-space: pre-wrap; }
    .log { margin-top: 24px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; border-bottom: 1px solid #e8edf4; padding: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>本地多智能体控制台</h1>
    <div class="row">
      <div>
        <label>选择智能体</label>
        <select id="agent"></select>
      </div>
      <div>
        <label>选择操作</label>
        <select id="operation"></select>
      </div>
    </div>

    <label style="margin-top:12px;">会话 ID（可选）</label>
    <input id="session" placeholder="留空自动生成" />

    <label style="margin-top:12px;">输入内容</label>
    <textarea id="message" placeholder="输入你要智能体执行的任务"></textarea>

    <div style="margin-top:12px;"><button id="run">执行</button></div>
    <div class="hint">提示：同一个 session_id 会延续上下文。你也可以调用单个智能体接口 `/hub/agents/{agent_id}/chat`。</div>

    <h3 style="margin-top:18px;">结果</h3>
    <pre id="output">等待执行...</pre>

    <div class="log">
      <h3>最近运行记录</h3>
      <table>
        <thead><tr><th>时间</th><th>Agent</th><th>Operation</th><th>Status</th><th>Session</th></tr></thead>
        <tbody id="runs"></tbody>
      </table>
    </div>
  </div>

<script>
async function loadAgents() {
  const data = await fetch('/hub/agents').then(r => r.json());
  const agentSel = document.getElementById('agent');
  agentSel.innerHTML = '';
  data.agents.forEach(a => {
    const opt = document.createElement('option');
    opt.value = a.id;
    opt.textContent = `${a.name} (${a.id})`;
    opt.dataset.operations = JSON.stringify(a.operations);
    agentSel.appendChild(opt);
  });
  refreshOperations();
}

function refreshOperations() {
  const agentSel = document.getElementById('agent');
  const operationSel = document.getElementById('operation');
  const selected = agentSel.options[agentSel.selectedIndex];
  const operations = selected ? JSON.parse(selected.dataset.operations) : [];
  operationSel.innerHTML = '';
  operations.forEach(op => {
    const opt = document.createElement('option');
    opt.value = op.id;
    opt.textContent = `${op.name} (${op.id})`;
    operationSel.appendChild(opt);
  });
}

async function loadRuns() {
  const data = await fetch('/hub/runs?limit=20').then(r => r.json());
  const tbody = document.getElementById('runs');
  tbody.innerHTML = '';
  data.runs.forEach(run => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${run.created_at}</td><td>${run.agent_id}</td><td>${run.operation_id}</td><td>${run.status}</td><td>${run.session_id}</td>`;
    tbody.appendChild(tr);
  });
}

async function runTask() {
  const payload = {
    agent_id: document.getElementById('agent').value,
    operation_id: document.getElementById('operation').value,
    message: document.getElementById('message').value,
    session_id: document.getElementById('session').value || null
  };

  const res = await fetch('/hub/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }).then(r => r.json());

  document.getElementById('output').textContent = res.output || JSON.stringify(res, null, 2);
  if (!document.getElementById('session').value && res.session_id) {
    document.getElementById('session').value = res.session_id;
  }
  await loadRuns();
}

window.addEventListener('DOMContentLoaded', async () => {
  await loadAgents();
  await loadRuns();
  document.getElementById('agent').addEventListener('change', refreshOperations);
  document.getElementById('run').addEventListener('click', runTask);
});
</script>
</body>
</html>
"""


@app.get("/hub/agents")
async def list_hub_agents(api_key: Optional[str] = Depends(verify_api_key)) -> dict:
    del api_key
    hub = get_hub_manager()
    return {"agents": hub.list_agents()}


@app.post("/hub/run", response_model=HubRunResponse)
async def hub_run(request: HubRunRequest, api_key: Optional[str] = Depends(verify_api_key)) -> HubRunResponse:
    del api_key
    hub = get_hub_manager()
    try:
        result = hub.run(
            agent_id=request.agent_id,
            operation_id=request.operation_id,
            message=request.message,
            session_id=request.session_id,
        )
        return HubRunResponse(**result.__dict__)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/hub/agents/{agent_id}/chat", response_model=HubRunResponse)
async def single_agent_chat(
    agent_id: str,
    request: ChatRequest,
    api_key: Optional[str] = Depends(verify_api_key),
) -> HubRunResponse:
    del api_key
    hub = get_hub_manager()
    runner = hub.get_agent(agent_id)

    operation_id = "chat"
    for item in hub.list_agents():
        if item["id"] == agent_id and item["operations"]:
            operation_id = item["operations"][0]["id"]
            break

    result = runner.run(
        message=request.message,
        operation_id=operation_id,
        session_id=request.session_id,
    )
    return HubRunResponse(**result.__dict__)


@app.get("/hub/runs")
async def list_hub_runs(
    limit: int = 50,
    agent_id: str | None = None,
    api_key: Optional[str] = Depends(verify_api_key),
) -> dict:
    del api_key
    hub = get_hub_manager()
    return {"runs": hub.list_runs(limit=limit, agent_id=agent_id)}


def run_server(host: str | None = None, port: int | None = None, reload: bool = False) -> None:
    uvicorn.run(
        "interfaces.api.main:app",
        host=host or settings.api_host,
        port=port or settings.api_port,
        reload=reload,
    )


if __name__ == "__main__":
    run_server()
