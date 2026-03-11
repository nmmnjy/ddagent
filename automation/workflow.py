"""工作流定义和执行引擎"""

from typing import Optional, Any, Callable, list, dict
from pydantic import BaseModel, Field
from datetime import datetime
from loguru import logger

from config.exceptions import DDAgentException


class WorkflowStep(BaseModel):
    """工作流步骤"""
    name: str
    tool: str
    arguments: dict = Field(default_factory=dict)
    condition: Optional[str] = None  # 执行条件
    on_error: Optional[str] = None  # 错误处理策略：skip, abort, retry


class Workflow(BaseModel):
    """工作流定义"""
    name: str
    description: str = ""
    steps: list[WorkflowStep] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class WorkflowExecution(BaseModel):
    """工作流执行实例"""
    workflow: Workflow
    status: str = "pending"  # pending, running, completed, failed
    current_step: int = 0
    results: list[dict] = Field(default_factory=list)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class WorkflowEngine:
    """工作流执行引擎"""

    def __init__(self):
        """初始化工作流引擎"""
        self._workflows: dict[str, Workflow] = {}
        self._executions: dict[str, WorkflowExecution] = {}
        self._tools: dict[str, Callable] = {}

        logger.info("工作流引擎初始化完成")

    def register_tool(self, name: str, func: Callable) -> None:
        """
        注册工具函数

        Args:
            name: 工具名称
            func: 工具函数
        """
        self._tools[name] = func
        logger.info(f"注册工作流工具：{name}")

    def register_workflow(self, workflow: Workflow) -> None:
        """
        注册工作流

        Args:
            workflow: 工作流定义
        """
        self._workflows[workflow.name] = workflow
        logger.info(f"注册工作流：{workflow.name}")

    def get_workflow(self, name: str) -> Optional[Workflow]:
        """获取工作流定义"""
        return self._workflows.get(name)

    def list_workflows(self) -> list[Workflow]:
        """列出所有工作流"""
        return list(self._workflows.values())

    def execute(
        self,
        workflow_name: str,
        context: Optional[dict] = None
    ) -> WorkflowExecution:
        """
        执行工作流

        Args:
            workflow_name: 工作流名称
            context: 执行上下文

        Returns:
            执行实例
        """
        workflow = self._workflows.get(workflow_name)
        if not workflow:
            raise DDAgentException(f"工作流不存在：{workflow_name}")

        # 创建执行实例
        execution_id = f"{workflow_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        execution = WorkflowExecution(
            workflow=workflow,
            started_at=datetime.now()
        )
        self._executions[execution_id] = execution

        logger.info(f"开始执行工作流：{workflow_name} (ID: {execution_id})")

        try:
            execution.status = "running"

            for i, step in enumerate(workflow.steps):
                execution.current_step = i

                # 检查条件
                if step.condition and not self._evaluate_condition(
                    step.condition,
                    context,
                    execution.results
                ):
                    logger.info(f"跳过步骤 {step.name} (条件不满足)")
                    execution.results.append({
                        "step": step.name,
                        "status": "skipped",
                        "reason": "condition_not_met"
                    })
                    continue

                # 执行步骤
                logger.info(f"执行步骤 {i + 1}/{len(workflow.steps)}: {step.name}")

                try:
                    result = self._execute_step(step, context)
                    execution.results.append({
                        "step": step.name,
                        "status": "success",
                        "result": result
                    })
                except Exception as e:
                    logger.error(f"步骤执行失败：{step.name} - {e}")

                    if step.on_error == "skip":
                        execution.results.append({
                            "step": step.name,
                            "status": "skipped",
                            "error": str(e)
                        })
                    elif step.on_error == "abort":
                        raise
                    else:  # retry or default
                        raise

            execution.status = "completed"
            execution.completed_at = datetime.now()
            logger.info(f"工作流执行完成：{workflow_name}")

        except Exception as e:
            execution.status = "failed"
            execution.error = str(e)
            execution.completed_at = datetime.now()
            logger.error(f"工作流执行失败：{workflow_name} - {e}")

        return execution

    def _execute_step(
        self,
        step: WorkflowStep,
        context: Optional[dict] = None
    ) -> Any:
        """执行单个工作流步骤"""
        tool = self._tools.get(step.tool)
        if not tool:
            # 尝试从 ToolRegistry 获取
            from tools.base import ToolRegistry
            tool_instance = ToolRegistry.get(step.tool)
            if tool_instance:
                result = tool_instance.execute(**step.arguments)
                if result.success:
                    return result.data
                else:
                    raise DDAgentException(result.error or "工具执行失败")
            raise DDAgentException(f"工具不存在：{step.tool}")

        # 解析参数（支持模板变量）
        arguments = self._resolve_arguments(step.arguments, context)
        return tool(**arguments)

    def _resolve_arguments(
        self,
        arguments: dict,
        context: Optional[dict] = None
    ) -> dict:
        """解析参数中的模板变量"""
        if not context:
            return arguments

        resolved = {}
        for key, value in arguments.items():
            if isinstance(value, str):
                # 简单的模板替换 {{key}} -> value
                for ctx_key, ctx_value in context.items():
                    value = value.replace(f"{{{{{ctx_key}}}}}", str(ctx_value))
            resolved[key] = value
        return resolved

    def _evaluate_condition(
        self,
        condition: str,
        context: Optional[dict],
        results: list[dict]
    ) -> bool:
        """评估执行条件"""
        # 简单实现，可以扩展为更复杂的条件表达式
        if condition.startswith("last_step_success"):
            return len(results) > 0 and results[-1].get("status") == "success"
        elif condition.startswith("last_step_failed"):
            return len(results) > 0 and results[-1].get("status") in ["failed", "error"]
        elif condition.startswith("has_result:"):
            tool_name = condition.split(":")[1]
            return any(
                r.get("step") == tool_name and r.get("status") == "success"
                for r in results
            )
        return True

    def get_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """获取执行实例"""
        return self._executions.get(execution_id)

    def list_executions(
        self,
        workflow_name: Optional[str] = None,
        status: Optional[str] = None
    ) -> list[WorkflowExecution]:
        """列出执行实例"""
        executions = list(self._executions.values())

        if workflow_name:
            executions = [
                e for e in executions
                if e.workflow.name == workflow_name
            ]

        if status:
            executions = [e for e in executions if e.status == status]

        return executions


# 全局实例
_engine: Optional[WorkflowEngine] = None


def get_workflow_engine() -> WorkflowEngine:
    """获取工作流引擎实例"""
    global _engine
    if _engine is None:
        _engine = WorkflowEngine()
    return _engine


# ===== 预定义工作流 =====

def create_file_backup_workflow(source_dir: str, backup_dir: str) -> Workflow:
    """创建文件备份工作流"""
    return Workflow(
        name="file_backup",
        description=f"备份 {source_dir} 到 {backup_dir}",
        steps=[
            WorkflowStep(
                name="list_files",
                tool="file_list",
                arguments={"path": source_dir}
            ),
            WorkflowStep(
                name="copy_files",
                tool="file_copy",
                arguments={
                    "src": f"{source_dir}/{{file}}",
                    "dst": f"{backup_dir}/{{file}}"
                },
                on_error="skip"
            )
        ]
    )


def create_web_scraper_workflow(urls: list[str]) -> Workflow:
    """创建网页抓取工作流"""
    steps = []
    for i, url in enumerate(urls):
        steps.append(
            WorkflowStep(
                name=f"scrape_{i}",
                tool="web_scrape",
                arguments={"url": url}
            )
        )

    return Workflow(
        name="web_scraper",
        description=f"抓取 {len(urls)} 个网页",
        steps=steps
    )
