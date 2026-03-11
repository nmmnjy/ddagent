"""Multi-agent orchestration manager."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Optional

from core.agent import DDAgent
from core.profiles import AgentProfile, DEFAULT_AGENT_PROFILES
from data.hub import AgentHubStore, get_hub_store


@dataclass(slots=True)
class HubRunResult:
    run_id: str
    session_id: str
    agent_id: str
    operation_id: str
    output: str
    success: bool
    error: Optional[str] = None


class AgentRunner:
    """Standalone runner that keeps a fixed agent profile."""

    def __init__(self, hub: "AgentHubManager", agent_id: str):
        self._hub = hub
        self._agent_id = agent_id

    def run(self, message: str, operation_id: str = "chat", session_id: str | None = None) -> HubRunResult:
        return self._hub.run(agent_id=self._agent_id, operation_id=operation_id, message=message, session_id=session_id)


class AgentHubManager:
    def __init__(
        self,
        profiles: list[AgentProfile] | None = None,
        store: AgentHubStore | None = None,
    ):
        self._profiles = {profile.id: profile for profile in (profiles or DEFAULT_AGENT_PROFILES)}
        self._store = store or get_hub_store()
        self._agents: dict[str, DDAgent] = {}

    def list_agents(self) -> list[dict]:
        return [
            {
                "id": profile.id,
                "name": profile.name,
                "description": profile.description,
                "operations": [{"id": op.id, "name": op.name} for op in profile.operations],
            }
            for profile in self._profiles.values()
        ]

    def get_agent(self, agent_id: str) -> AgentRunner:
        self._get_profile(agent_id)
        return AgentRunner(self, agent_id)

    def run(
        self,
        agent_id: str,
        operation_id: str,
        message: str,
        session_id: str | None = None,
    ) -> HubRunResult:
        profile = self._get_profile(agent_id)
        operation = self._get_operation(profile, operation_id)

        run_id = str(uuid.uuid4())
        session_id = session_id or str(uuid.uuid4())
        namespaced_session = f"{agent_id}:{session_id}"

        self._store.create_run(
            run_id=run_id,
            session_id=session_id,
            agent_id=agent_id,
            operation_id=operation_id,
            user_input=message,
            status="running",
        )

        agent = self._agents.get(agent_id)
        if not agent:
            agent = DDAgent(auto_register_tools=False)
            self._agents[agent_id] = agent

        full_input = self._build_prompt(profile=profile, operation_instruction=operation.instruction, user_input=message)

        output = ""
        success = True
        error = None
        try:
            result = agent.run(input_text=full_input, session_id=namespaced_session)
            output = result if isinstance(result, str) else ""
        except Exception as exc:
            success = False
            error = str(exc)
            output = f"执行失败: {exc}"

        self._store.finish_run(
            run_id=run_id,
            assistant_output=output,
            status="success" if success else "failed",
            error=error,
        )

        return HubRunResult(
            run_id=run_id,
            session_id=session_id,
            agent_id=agent_id,
            operation_id=operation_id,
            output=output,
            success=success,
            error=error,
        )

    def list_runs(self, limit: int = 50, agent_id: str | None = None) -> list[dict]:
        return self._store.list_runs(limit=limit, agent_id=agent_id)

    def _get_profile(self, agent_id: str) -> AgentProfile:
        profile = self._profiles.get(agent_id)
        if not profile:
            raise ValueError(f"Unknown agent_id: {agent_id}")
        return profile

    @staticmethod
    def _get_operation(profile: AgentProfile, operation_id: str):
        for operation in profile.operations:
            if operation.id == operation_id:
                return operation
        raise ValueError(f"Unknown operation_id '{operation_id}' for agent '{profile.id}'")

    @staticmethod
    def _build_prompt(profile: AgentProfile, operation_instruction: str, user_input: str) -> str:
        return (
            "[AGENT_PROFILE]\n"
            f"name: {profile.name}\n"
            f"description: {profile.description}\n"
            f"instruction: {profile.instruction}\n\n"
            "[OPERATION]\n"
            f"instruction: {operation_instruction}\n\n"
            "[USER_INPUT]\n"
            f"{user_input}"
        )


_hub_manager: AgentHubManager | None = None


def get_hub_manager() -> AgentHubManager:
    global _hub_manager
    if _hub_manager is None:
        _hub_manager = AgentHubManager()
    return _hub_manager
