"""Agent main class."""

import uuid
from typing import Generator, Optional

from loguru import logger

from core.graph import get_agent_graph
from core.types import AgentState
from models.ollama_client import get_ollama_client
from tools import register_all_tools
from tools.base import ToolRegistry


class DDAgent:
    def __init__(self, auto_register_tools: bool = True):
        if auto_register_tools:
            register_all_tools()
            logger.info("All tools registered")

        self.graph = get_agent_graph()
        self.client = get_ollama_client()
        self.sessions: dict[str, AgentState] = {}

        logger.info("DDAgent initialized")

    def _get_or_create_state(self, input_text: str, session_id: Optional[str] = None) -> AgentState:
        resolved_session_id = session_id or str(uuid.uuid4())
        state = self.sessions.get(resolved_session_id) or AgentState(session_id=resolved_session_id)
        state.session_id = resolved_session_id
        state.input = input_text
        state.next_node = None
        state.error = None
        state.output = None
        state.add_message("user", input_text)
        return state

    def run(
        self,
        input_text: str,
        session_id: Optional[str] = None,
        stream: bool = False,
    ) -> str | Generator[str, None, None]:
        if stream:
            return self.run_stream(input_text=input_text, session_id=session_id)

        state = self._get_or_create_state(input_text=input_text, session_id=session_id)

        logger.info(f"Run agent session={state.session_id} input={input_text[:80]}")
        try:
            final_state = self.graph.invoke(state)
            self.sessions[final_state.session_id] = final_state
            return final_state.output or "抱歉，我无法处理这个请求。"
        except Exception as exc:
            logger.exception("Agent run failed")
            return f"执行出错: {exc}"

    async def run_async(
        self,
        input_text: str,
        session_id: Optional[str] = None,
        stream: bool = False,
    ) -> str | Generator[str, None, None]:
        import asyncio

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.run(input_text, session_id, stream))

    def run_stream(self, input_text: str, session_id: Optional[str] = None) -> Generator[str, None, None]:
        state = self._get_or_create_state(input_text=input_text, session_id=session_id)

        try:
            latest_state = state
            for chunk in self.graph.stream(state):
                if "responder" not in chunk:
                    continue
                responder_state = chunk["responder"]
                output = getattr(responder_state, "output", None)
                if output:
                    latest_state = responder_state
                    yield output

            self.sessions[latest_state.session_id] = latest_state
        except Exception as exc:
            logger.exception("Stream run failed")
            yield f"执行出错: {exc}"

    def get_session(self, session_id: str) -> Optional[AgentState]:
        return self.sessions.get(session_id)

    def clear_session(self, session_id: str) -> bool:
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Session cleared: {session_id}")
            return True
        return False

    def clear_all_sessions(self) -> None:
        self.sessions.clear()
        logger.info("All sessions cleared")

    def get_status(self) -> dict:
        return {
            "model": self.client.model,
            "model_available": self.client.is_available(),
            "tools": [tool.name for tool in ToolRegistry.list_tools()],
            "active_sessions": len(self.sessions),
        }


_agent_instance: Optional[DDAgent] = None


def get_agent() -> DDAgent:
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = DDAgent()
    return _agent_instance


def reset_agent() -> None:
    global _agent_instance
    if _agent_instance:
        _agent_instance.clear_all_sessions()
    _agent_instance = None
