"""Agent 核心测试"""

import pytest
from unittest.mock import patch

from core.types import AgentState, AgentMessage, ToolCall
from core.nodes import extract_json
from core.agent import DDAgent


class TestAgentState:
    """测试 Agent 状态"""

    def test_create_state(self):
        """测试创建状态"""
        state = AgentState(input="Test input")

        assert state.input == "Test input"
        assert state.messages == []
        assert state.tool_calls == []

    def test_add_message(self):
        """测试添加消息"""
        state = AgentState()
        state.add_message("user", "Hello")
        state.add_message("assistant", "Hi there")

        assert len(state.messages) == 2
        assert state.messages[0].role == "user"
        assert state.messages[1].role == "assistant"

    def test_add_tool_call(self):
        """测试添加工具调用"""
        state = AgentState()
        state.add_tool_call(
            name="file_read",
            arguments={"path": "/test.txt"},
            result={"content": "test"}
        )

        assert len(state.tool_calls) == 1
        assert state.tool_calls[0].name == "file_read"

    def test_get_conversation_history(self):
        """测试获取对话历史"""
        state = AgentState()
        state.add_message("user", "Hello")
        state.add_message("assistant", "Hi")

        history = state.getconversation_history()

        assert len(history) == 2
        assert history[0] == {"role": "user", "content": "Hello"}
        assert history[1] == {"role": "assistant", "content": "Hi"}


class TestExtractJson:
    """测试 JSON 提取"""

    def test_extract_plain_json(self):
        """测试提取普通 JSON"""
        text = '{"intent": "chat", "confidence": 0.9}'
        result = extract_json(text)

        assert result["intent"] == "chat"
        assert result["confidence"] == 0.9

    def test_extract_json_code_block(self):
        """测试提取代码块中的 JSON"""
        text = '''```json
{"intent": "tool_use"}
```'''
        result = extract_json(text)

        assert result["intent"] == "tool_use"

    def test_extract_json_with_text(self):
        """测试提取混合文本中的 JSON"""
        text = '''好的，我来分析：
{"intent": "analysis", "steps": ["step1", "step2"]}
这是分析结果。'''
        result = extract_json(text)

        assert result["intent"] == "analysis"

    def test_extract_empty_on_invalid(self):
        """测试无效 JSON 返回空字典"""
        text = "这不是 JSON"
        result = extract_json(text)

        assert result == {}


class TestDDAgent:
    """测试 DDAgent"""

    def test_agent_initialization(self):
        """测试 Agent 初始化"""
        agent = DDAgent(auto_register_tools=False)

        assert agent.graph is not None
        assert agent.client is not None
        assert len(agent.sessions) == 0

    def test_agent_run(self):
        """测试 Agent 运行（需要 Ollama 服务）"""
        agent = DDAgent(auto_register_tools=False)

        # 注意：这个测试需要 Ollama 服务运行
        # response = agent.run("Hello")
        # assert isinstance(response, str)

    def test_session_management(self):
        """测试会话管理"""
        agent = DDAgent(auto_register_tools=False)

        # 创建会话
        agent.run("Test", session_id="test-session")
        assert "test-session" in agent.sessions

        # 清除会话
        agent.clear_session("test-session")
        assert "test-session" not in agent.sessions


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
