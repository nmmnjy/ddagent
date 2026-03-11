"""LangGraph workflow definition with local fallback."""

from __future__ import annotations

from typing import Literal, Optional

from loguru import logger

from core.nodes import executor_node, planner_node, responder_node, router_node
from core.types import AgentState

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover - depends on runtime env
    END = "__end__"
    StateGraph = None


def route_after_router(state: AgentState) -> Literal["planner", "responder"]:
    if state.next_node in {"planner", "responder"}:
        return state.next_node

    if state.intent in {"tool_use", "analysis", "automation"}:
        return "planner"
    return "responder"


def route_after_executor(state: AgentState) -> Literal["planner", "responder"]:
    if state.next_node in {"planner", "responder"}:
        return state.next_node

    if state.current_step < state.total_steps:
        return "planner"
    return "responder"


class _LocalGraph:
    """Fallback graph runner when langgraph is unavailable."""

    def invoke(self, state: AgentState) -> AgentState:
        state = router_node(state)
        next_node = route_after_router(state)

        while True:
            if next_node == "planner":
                state = planner_node(state)
                state = executor_node(state)
                next_node = route_after_executor(state)
                if next_node == "planner" and state.iteration_count < state.max_iterations:
                    continue

            state = responder_node(state)
            return state

    def stream(self, state: AgentState):
        final_state = self.invoke(state)
        yield {"responder": final_state}


def create_agent_graph():
    if StateGraph is None:
        logger.warning("langgraph is not installed, using local fallback graph")
        return _LocalGraph()

    logger.info("Creating agent graph")
    workflow = StateGraph(AgentState)

    workflow.add_node("router", router_node)
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("responder", responder_node)

    workflow.set_entry_point("router")

    workflow.add_conditional_edges(
        "router",
        route_after_router,
        {"planner": "planner", "responder": "responder"},
    )

    workflow.add_edge("planner", "executor")

    workflow.add_conditional_edges(
        "executor",
        route_after_executor,
        {"planner": "planner", "responder": "responder"},
    )

    workflow.add_edge("responder", END)
    return workflow.compile()


_agent_graph: Optional[object] = None


def get_agent_graph():
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = create_agent_graph()
    return _agent_graph


def reset_agent_graph() -> None:
    global _agent_graph
    _agent_graph = None
