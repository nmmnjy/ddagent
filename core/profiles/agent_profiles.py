"""Agent profiles for the local multi-agent hub."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class OperationProfile:
    id: str
    name: str
    instruction: str


@dataclass(slots=True)
class AgentProfile:
    id: str
    name: str
    description: str
    instruction: str
    operations: list[OperationProfile] = field(default_factory=list)


DEFAULT_AGENT_PROFILES: list[AgentProfile] = [
    AgentProfile(
        id="assistant",
        name="通用助理",
        description="通用问答、任务拆解、日常协助。",
        instruction="你是一个稳健的个人智能助理，优先给出可执行、清晰、简洁的答案。",
        operations=[
            OperationProfile(id="chat", name="普通对话", instruction="以对话方式回答用户问题。"),
            OperationProfile(id="plan", name="任务规划", instruction="先给出分步计划，再执行必要操作。"),
        ],
    ),
    AgentProfile(
        id="operator",
        name="本地操作员",
        description="偏文件、命令和系统信息操作。",
        instruction="你是本地操作型智能体，优先使用本地工具完成文件和系统相关任务，先解释风险再执行。",
        operations=[
            OperationProfile(id="file_ops", name="文件处理", instruction="优先处理文件读取、整理、搜索、写入等任务。"),
            OperationProfile(id="system_ops", name="系统操作", instruction="优先使用系统命令与环境信息工具，并明确潜在风险。"),
        ],
    ),
    AgentProfile(
        id="analyst",
        name="数据分析师",
        description="偏分析、总结、报告输出。",
        instruction="你是数据分析智能体，优先结构化输出结论、依据与下一步建议。",
        operations=[
            OperationProfile(id="analyze", name="分析总结", instruction="进行结构化分析并给出结论。"),
            OperationProfile(id="report", name="生成报告", instruction="输出可直接复用的报告文本。"),
        ],
    ),
]
