"""Agent node implementations for LangGraph workflow."""

import json
import re
from typing import Any

from loguru import logger

from core.types import AgentState
from models.ollama_client import get_ollama_client
from tools.base import ToolRegistry


ROUTER_SYSTEM_PROMPT = """You are an intent router.
Classify the user request into one of: chat, tool_use, analysis, automation.
Return JSON only, format: {"intent": "chat"}.
"""

PLANNER_SYSTEM_PROMPT = """You are a task planner.
Given user request and available tools, produce JSON only:
{
  "plan": "brief plan",
  "steps": ["step 1", "step 2"],
  "tools": ["tool_a", "tool_b"]
}
If no tool is needed, keep steps minimal.
"""

EXECUTOR_SYSTEM_PROMPT = """You are a tool execution assistant.
Available tools schema:
{tools_schema}

If a tool call is required, return JSON only:
{"tool": "tool_name", "arguments": {"arg": "value"}}
If no tool call is required, return the final user-facing text directly.
"""

RESPONDER_SYSTEM_PROMPT = """You are a helpful assistant.
Generate a concise and practical final response for the user.
"""


def router_node(state: AgentState) -> AgentState:
    logger.info(f"router_node input={state.input[:120]}")
    client = get_ollama_client()

    try:
        response = client.generate(
            prompt=state.input,
            system=ROUTER_SYSTEM_PROMPT,
            options={"temperature": 0.2},
        )
        intent = extract_json(response).get("intent", "chat")
        if intent not in {"chat", "tool_use", "analysis", "automation"}:
            intent = "chat"

        state.intent = intent
        state.next_node = "planner" if intent in {"tool_use", "analysis", "automation"} else "responder"
    except Exception as exc:
        logger.exception("router_node failed")
        state.error = str(exc)
        state.next_node = "responder"

    return state


def planner_node(state: AgentState) -> AgentState:
    logger.info(f"planner_node intent={state.intent} step={state.current_step}/{state.total_steps}")
    client = get_ollama_client()

    tools_hint = json.dumps(
        [{"name": t.name, "description": t.description} for t in ToolRegistry.list_tools()],
        ensure_ascii=False,
    )

    history = state.get_conversation_history()
    prompt = (
        f"User request: {state.input}\n\n"
        f"Conversation history: {json.dumps(history[-8:], ensure_ascii=False)}\n\n"
        f"Available tools: {tools_hint}\n"
    )

    try:
        response = client.generate(
            prompt=prompt,
            system=PLANNER_SYSTEM_PROMPT,
            options={"temperature": 0.4},
        )
        plan_data = extract_json(response)

        if not state.plan:
            state.plan = plan_data.get("plan") or response

        steps = plan_data.get("steps") or []
        if isinstance(steps, list):
            state.plan_steps = [str(step) for step in steps if str(step).strip()]

        if not state.plan_steps:
            state.plan_steps = ["Respond directly to the user."]

        state.total_steps = len(state.plan_steps)
        if state.current_step >= state.total_steps:
            state.current_step = 0

        state.next_node = "executor"
    except Exception as exc:
        logger.exception("planner_node failed")
        state.error = str(exc)
        state.next_node = "responder"

    return state


def executor_node(state: AgentState) -> AgentState:
    logger.info(f"executor_node iteration={state.iteration_count} step={state.current_step}/{state.total_steps}")

    if state.iteration_count >= state.max_iterations:
        state.error = f"Max iterations reached: {state.max_iterations}"
        state.next_node = "responder"
        return state

    state.iteration_count += 1
    client = get_ollama_client()

    tools_schema = json.dumps(ToolRegistry.get_tool_schemas(), ensure_ascii=False, indent=2)
    current_step = (
        state.plan_steps[state.current_step]
        if state.plan_steps and state.current_step < len(state.plan_steps)
        else "Respond to user."
    )

    exec_prompt = (
        f"User request: {state.input}\n"
        f"Plan: {state.plan}\n"
        f"Current step: {current_step}\n"
        f"Completed tool calls: {json.dumps([tc.model_dump() for tc in state.tool_calls[-5:]], ensure_ascii=False)}\n"
    )

    try:
        response = client.generate(
            prompt=exec_prompt,
            system=EXECUTOR_SYSTEM_PROMPT.format(tools_schema=tools_schema),
            options={"temperature": 0.2},
        )

        tool_call = extract_json(response)
        if isinstance(tool_call, dict) and "tool" in tool_call and "arguments" in tool_call:
            tool_name = str(tool_call["tool"])
            arguments: dict[str, Any] = tool_call.get("arguments") or {}
            tool = ToolRegistry.get(tool_name)

            if not tool:
                state.error = f"Tool not found: {tool_name}"
                state.next_node = "responder"
                return state

            if not tool.validate_input(**arguments):
                state.add_tool_call(name=tool_name, arguments=arguments, error="Invalid tool arguments")
                state.error = f"Invalid arguments for tool: {tool_name}"
                state.next_node = "responder"
                return state

            result = tool.execute(**arguments)
            state.add_tool_call(
                name=tool_name,
                arguments=arguments,
                result=result.data if result.success else None,
                error=result.error if not result.success else None,
            )

            state.current_step += 1
            if state.current_step >= state.total_steps:
                state.next_node = "responder"
            else:
                state.next_node = "planner"
        else:
            state.output = response
            state.next_node = "responder"
    except Exception as exc:
        logger.exception("executor_node failed")
        state.error = str(exc)
        state.next_node = "responder"

    return state


def responder_node(state: AgentState) -> AgentState:
    logger.info("responder_node")
    client = get_ollama_client()

    try:
        tool_summary = []
        for tc in state.tool_calls[-8:]:
            if tc.error:
                tool_summary.append(f"{tc.name}: error={tc.error}")
            else:
                tool_summary.append(f"{tc.name}: success")

        context = (
            f"User input: {state.input}\n"
            f"Intent: {state.intent}\n"
            f"Plan: {state.plan}\n"
            f"Tool summary: {tool_summary}\n"
            f"Draft output: {state.output or ''}\n"
            f"Error: {state.error or ''}\n"
        )

        response = client.generate(
            prompt=context,
            system=RESPONDER_SYSTEM_PROMPT,
            options={"temperature": 0.6},
        )

        state.output = response
        state.add_message("assistant", response)
    except Exception as exc:
        logger.exception("responder_node failed")
        state.output = f"抱歉，处理请求时出现错误: {exc}"
        state.add_message("assistant", state.output)

    return state


def extract_json(text: str) -> dict:
    """Extract first valid JSON object from model output."""
    if not text:
        return {}

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    patterns = [
        r"```json\s*(.*?)\s*```",
        r"```\s*(.*?)\s*```",
        r"\{[\s\S]*\}",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if not match:
            continue
        candidate = match.group(1) if match.lastindex else match.group(0)
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue

    decoder = json.JSONDecoder()
    for idx, char in enumerate(text):
        if char != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(text[idx:])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue

    logger.warning(f"Failed to parse JSON from: {text[:200]}")
    return {}


NODES = {
    "router": router_node,
    "planner": planner_node,
    "executor": executor_node,
    "responder": responder_node,
}

