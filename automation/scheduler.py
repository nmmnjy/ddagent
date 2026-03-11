"""定时任务和调度器"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from typing import Optional, Callable, Any, dict
from datetime import datetime
from loguru import logger

from config.exceptions import DDAgentException


class TaskScheduler:
    """任务调度器"""

    def __init__(self):
        """初始化调度器"""
        self.scheduler = BackgroundScheduler(
            timezone="Asia/Shanghai",
            job_defaults={
                "coalesce": True,
                "max_instances": 1,
                "misfire_grace_time": 60
            }
        )
        self._tasks: dict[str, dict] = {}

        logger.info("任务调度器初始化完成")

    def start(self) -> None:
        """启动调度器"""
        self.scheduler.start()
        logger.info("任务调度器已启动")

    def shutdown(self, wait: bool = True) -> None:
        """关闭调度器"""
        self.scheduler.shutdown(wait=wait)
        logger.info("任务调度器已关闭")

    def add_cron_job(
        self,
        task_id: str,
        func: Callable,
        cron_expr: str,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None,
        description: str = ""
    ) -> bool:
        """
        添加 Cron 定时任务

        Args:
            task_id: 任务 ID
            func: 任务函数
            cron_expr: Cron 表达式 (如："0 9 * * *" 每天 9 点)
            args: 位置参数
            kwargs: 关键字参数
            description: 任务描述

        Returns:
            是否成功
        """
        try:
            # 解析 Cron 表达式
            parts = cron_expr.split()
            if len(parts) == 5:
                minute, hour, day, month, day_of_week = parts
            elif len(parts) == 6:
                minute, hour, day, month, day_of_week, year = parts
            else:
                raise ValueError("无效的 Cron 表达式")

            trigger = CronTrigger(
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week
            )

            self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=task_id,
                args=args or [],
                kwargs=kwargs or {},
                name=description or task_id,
                replace_existing=True
            )

            self._tasks[task_id] = {
                "type": "cron",
                "cron": cron_expr,
                "func": func.__name__,
                "description": description,
                "created_at": datetime.now()
            }

            logger.info(f"添加 Cron 任务：{task_id} ({cron_expr})")
            return True

        except Exception as e:
            logger.error(f"添加 Cron 任务失败：{e}")
            raise DDAgentException(f"添加任务失败：{str(e)}")

    def add_interval_job(
        self,
        task_id: str,
        func: Callable,
        seconds: int = 0,
        minutes: int = 0,
        hours: int = 0,
        days: int = 0,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None,
        description: str = ""
    ) -> bool:
        """
        添加间隔任务

        Args:
            task_id: 任务 ID
            func: 任务函数
            seconds: 秒数
            minutes: 分钟数
            hours: 小时数
            days: 天数
            args: 位置参数
            kwargs: 关键字参数
            description: 任务描述

        Returns:
            是否成功
        """
        try:
            trigger = IntervalTrigger(
                seconds=seconds,
                minutes=minutes,
                hours=hours,
                days=days
            )

            self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=task_id,
                args=args or [],
                kwargs=kwargs or {},
                name=description or task_id,
                replace_existing=True
            )

            self._tasks[task_id] = {
                "type": "interval",
                "interval": f"{days}d{hours}h{minutes}m{seconds}s",
                "func": func.__name__,
                "description": description,
                "created_at": datetime.now()
            }

            logger.info(f"添加间隔任务：{task_id} (每 {days}天{hours}小时{minutes}分钟{seconds}秒)")
            return True

        except Exception as e:
            logger.error(f"添加间隔任务失败：{e}")
            raise DDAgentException(f"添加任务失败：{str(e)}")

    def add_onetime_job(
        self,
        task_id: str,
        func: Callable,
        run_date: datetime,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None,
        description: str = ""
    ) -> bool:
        """
        添加一次性任务

        Args:
            task_id: 任务 ID
            func: 任务函数
            run_date: 执行时间
            args: 位置参数
            kwargs: 关键字参数
            description: 任务描述

        Returns:
            是否成功
        """
        try:
            trigger = DateTrigger(run_date=run_date)

            self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=task_id,
                args=args or [],
                kwargs=kwargs or {},
                name=description or task_id,
                replace_existing=True
            )

            self._tasks[task_id] = {
                "type": "onetime",
                "run_date": run_date.isoformat(),
                "func": func.__name__,
                "description": description,
                "created_at": datetime.now()
            }

            logger.info(f"添加一次性任务：{task_id} ({run_date})")
            return True

        except Exception as e:
            logger.error(f"添加一次性任务失败：{e}")
            raise DDAgentException(f"添加任务失败：{str(e)}")

    def remove_job(self, task_id: str) -> bool:
        """移除任务"""
        try:
            self.scheduler.remove_job(task_id)
            if task_id in self._tasks:
                del self._tasks[task_id]
            logger.info(f"移除任务：{task_id}")
            return True
        except Exception as e:
            logger.error(f"移除任务失败：{e}")
            return False

    def get_job(self, task_id: str) -> Optional[dict]:
        """获取任务信息"""
        return self._tasks.get(task_id)

    def list_jobs(self) -> list[dict]:
        """列出所有任务"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None
            })
        return jobs

    def pause_job(self, task_id: str) -> bool:
        """暂停任务"""
        try:
            self.scheduler.pause_job(task_id)
            logger.info(f"暂停任务：{task_id}")
            return True
        except Exception as e:
            logger.error(f"暂停任务失败：{e}")
            return False

    def resume_job(self, task_id: str) -> bool:
        """恢复任务"""
        try:
            self.scheduler.resume_job(task_id)
            logger.info(f"恢复任务：{task_id}")
            return True
        except Exception as e:
            logger.error(f"恢复任务失败：{e}")
            return False


# 全局实例
_scheduler: Optional[TaskScheduler] = None


def get_scheduler() -> TaskScheduler:
    """获取调度器实例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = TaskScheduler()
        _scheduler.start()
    return _scheduler


def shutdown_scheduler():
    """关闭调度器"""
    global _scheduler
    if _scheduler:
        _scheduler.shutdown()
        _scheduler = None
