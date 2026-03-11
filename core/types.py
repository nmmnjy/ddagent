"""Agent state and message types."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class AgentMessage(BaseModel):
    """Single conversation message."""

    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict = Field(default_factory=dict)


class ToolCall(BaseModel):
    """Tool invocation record."""

    name: str
    arguments: dict
    result: Optional[Any] = None
    error: Optional[str] = None


class AgentState(BaseModel):
    """Shared graph state for the agent workflow."""

    input: str = ""
    messages: list[AgentMessage] = Field(default_factory=list)
    tool_calls: list[ToolCall] = Field(default_factory=list)

    intent: Optional[str] = None
    plan: Optional[str] = None
    plan_steps: list[str] = Field(default_factory=list)
    current_step: int = 0
    total_steps: int = 0
    iteration_count: int = 0
    max_iterations: int = 6

    output: Optional[str] = None

    next_node: Optional[str] = None
    error: Optional[str] = None

    session_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def add_message(self, role: str, content: str, **metadata) -> None:
        self.messages.append(AgentMessage(role=role, content=content, metadata=metadata))
        self.updated_at = datetime.now()

    def add_tool_call(
        self,
        name: str,
        arguments: dict,
        result: Any = None,
        error: Optional[str] = None,
    ) -> None:
        self.tool_calls.append(ToolCall(name=name, arguments=arguments, result=result, error=error))
        self.updated_at = datetime.now()

    def get_conversation_history(self) -> list[dict]:
        return [{"role": msg.role, "content": msg.content} for msg in self.messages]

    def getconversation_history(self) -> list[dict]:
        """Backward-compatible alias."""
        return self.get_conversation_history()

    def copy(self) -> "AgentState":
        return AgentState(
            input=self.input,
            messages=self.messages.copy(),
            tool_calls=self.tool_calls.copy(),
            intent=self.intent,
            plan=self.plan,
            plan_steps=self.plan_steps.copy(),
            current_step=self.current_step,
            total_steps=self.total_steps,
            iteration_count=self.iteration_count,
            max_iterations=self.max_iterations,
            output=self.output,
            next_node=self.next_node,
            error=self.error,
            session_id=self.session_id,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )
