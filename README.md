# DDAgent - 个人智能体

一个基于 LangGraph 和 Ollama 的本地个人智能体，提供任务自动化、知识管理和数据分析能力。

## 功能特性

- **多交互方式**: CLI、API 服务、聊天应用集成
- **本地 AI 模型**: 支持 Ollama 运行的各类开源模型
- **自动化工具**: 文件处理、Web 抓取、浏览器自动化
- **灵活扩展**: 模块化设计，易于添加工具和功能

## 系统要求

- Python 3.11+
- Ollama (https://ollama.ai)
- 推荐：NVIDIA GPU (用于本地模型推理)

## 快速开始

### 1. 安装依赖

```bash
# 进入项目目录
cd D:\Projects\ddagent

# 安装 Python 依赖
pip install -e ".[dev]"

# 安装 Playwright 浏览器
playwright install
```

### 2. 配置环境

```bash
# 复制环境配置模板
cp .env.example .env

# 编辑 .env 文件，配置你的参数
```

### 3. 启动 Ollama

```bash
# 安装 Ollama: https://ollama.ai

# 拉取推荐模型 (Qwen2.5 中文能力强)
ollama pull qwen2.5:7b

# 或者使用更大的模型 (需要更多显存)
ollama pull qwen2.5:14b
```

### 4. 运行

**CLI 方式:**
```bash
# 对话
ddagent chat "帮我分析当前目录下的文件结构"

# 交互式对话
ddagent interactive

# 查看可用工具
ddagent tools

# 检查状态
ddagent status
```

**API 服务:**
```bash
# 启动 API 服务
ddagent serve --host 0.0.0.0 --port 8000

# 访问 API 文档
# http://localhost:8000/docs
```

**Python 脚本:**
```python
from core.agent import get_agent

agent = get_agent()
response = agent.run("帮我列出当前目录的所有 Python 文件")
print(response)
```

## CLI 命令详解

```bash
# 对话
ddagent chat "你的问题" [-s 会话 ID] [-v 详细模式]

# 交互式对话
ddagent interactive [-s 会话 ID]

# 列出工具
ddagent tools

# 启动 API 服务
ddagent serve [-h 主机] [-p 端口] [--reload]

# 检查状态
ddagent status

# 管理模型
ddagent model list
ddagent model pull qwen2.5:7b

# 查看配置
ddagent config
```

## API 接口

| 接口 | 方法 | 描述 |
|------|------|------|
| `/` | GET | 根路径 |
| `/health` | GET | 健康检查 |
| `/status` | GET | 获取 Agent 状态 |
| `/chat` | POST | 聊天接口 |
| `/chat/stream` | POST | 流式聊天 |
| `/tools` | GET | 列出可用工具 |
| `/sessions` | GET | 列出会话 |
| `/sessions/{id}` | GET/DELETE | 会话详情/删除 |

## 可用工具

### 文件操作
- `file_read` - 读取文件内容
- `file_write` - 写入文件内容
- `file_list` - 列出目录文件
- `file_search` - 搜索文件
- `file_copy` - 复制文件
- `file_move` - 移动文件
- `file_delete` - 删除文件

### 数据库操作
- `db_query` - SQL 查询 (只读)
- `db_execute` - SQL 写操作
- `db_list_tables` - 列出表
- `db_describe_table` - 查看表结构

### Web 操作
- `http_get` - HTTP GET 请求
- `web_scrape` - 抓取网页内容
- `web_search` - Web 搜索

### 浏览器自动化 (需安装 Playwright)
- `browser_navigate` - 打开网页
- `browser_screenshot` - 网页截图
- `browser_extract` - 提取内容
- `browser_click` - 点击元素
- `browser_fill` - 填写表单

### 系统操作
- `shell_execute` - 执行 Shell 命令
- `system_info` - 获取系统信息
- `get_datetime` - 获取当前时间
- `path_info` - 获取路径信息

## 项目结构

```
ddagent/
├── config/           # 配置管理
│   ├── settings.py   # 配置设置
│   └── exceptions.py # 异常定义
├── core/             # Agent 核心 (LangGraph)
│   ├── agent.py      # Agent 主类
│   ├── graph.py      # 状态图定义
│   ├── nodes.py      # 节点实现
│   └── types.py      # 类型定义
├── models/           # 模型客户端
│   ├── ollama_client.py
│   └── message_types.py
├── tools/            # 工具集
│   ├── base.py       # 工具基类
│   ├── file_tools.py
│   ├── database_tools.py
│   ├── web_tools.py
│   ├── browser_tools.py
│   └── system_tools.py
├── interfaces/       # 交互接口
│   ├── cli/          # CLI 接口
│   ├── api/          # API 接口
│   └── wechat.py     # 微信集成
├── automation/       # 自动化
│   ├── scheduler.py  # 定时任务
│   ├── file_monitor.py # 文件监控
│   └── workflow.py   # 工作流
├── data/             # 数据适配
│   ├── database.py   # 数据库管理
│   └── api_client.py # API 客户端
└── tests/            # 测试
```

## 开发指南

### 添加新工具

```python
# tools/my_tool.py
from tools.base import Tool, ToolInput, ToolResult

class MyToolInput(ToolInput):
    param1: str
    param2: int = 10

class MyTool(Tool):
    name = "my_tool"
    description = "我的工具"
    input_schema = MyToolInput

    def execute(self, param1: str, param2: int = 10) -> ToolResult:
        # 实现工具逻辑
        return ToolResult.ok(data={"result": "success"})

# 注册工具
from tools.base import ToolRegistry
ToolRegistry.register(MyTool())
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_tools.py -v

# 生成覆盖率报告
pytest --cov=ddagent --cov-report=html
```

### 代码质量

```bash
# 格式化
black .

# Lint
ruff check .

# 类型检查
mypy .
```

## 常见问题

### Ollama 连接失败
确保 Ollama 服务正在运行：
```bash
ollama serve
```

### 模型响应慢
- 使用更小的模型 (如 qwen2.5:7b)
- 增加 Ollama 超时配置
- 确保有足够的 GPU 显存

### 浏览器自动化不工作
```bash
# 重新安装 Playwright 浏览器
playwright install chromium
```

## 推荐模型

| 模型 | 显存需求 | 中文能力 | 速度 |
|------|---------|---------|------|
| qwen2.5:7b | ~8GB | 优秀 | 快 |
| qwen2.5:14b | ~16GB | 优秀 | 中 |
| llama3:8b | ~8GB | 良好 | 快 |
| mistral:7b | ~8GB | 一般 | 快 |

## License

MIT

## 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph)
- [Ollama](https://ollama.ai)
- [FastAPI](https://fastapi.tiangolo.com)
- [Playwright](https://playwright.dev)
