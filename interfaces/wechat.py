"""微信集成模块（可选）"""

# 注意：需要安装 wechatpy: pip install wechatpy

from typing import Optional, Callable
from loguru import logger

try:
    from wechatpy.enterprise import WeChatClient
    from wechatpy.exceptions import WeChatClientException
    WECHAT_AVAILABLE = True
except ImportError:
    WECHAT_AVAILABLE = False
    logger.warning("wechatpy 未安装，微信功能不可用")


class WeChatIntegration:
    """企业微信集成"""

    def __init__(
        self,
        corp_id: str,
        agent_secret: str,
        agent_id: int = 1000001
    ):
        """
        初始化微信集成

        Args:
            corp_id: 企业 ID
            agent_secret: 应用 Secret
            agent_id: 应用 ID
        """
        if not WECHAT_AVAILABLE:
            raise ImportError("请安装 wechatpy: pip install wechatpy")

        self.corp_id = corp_id
        self.agent_id = agent_id

        self.client = WeChatClient(corp_id, agent_secret)
        logger.info(f"微信集成初始化完成 - 企业：{corp_id}")

        self._message_handler: Optional[Callable] = None

    def set_message_handler(self, handler: Callable) -> None:
        """
        设置消息处理器

        Args:
            handler: 消息处理函数 (接收消息内容，返回回复内容)
        """
        self._message_handler = handler
        logger.info("设置消息处理器")

    def send_message(self, user_id: str, content: str) -> bool:
        """
        发送文本消息

        Args:
            user_id: 用户 ID
            content: 消息内容

        Returns:
            是否成功
        """
        try:
            self.client.message.send_text(
                agent_id=self.agent_id,
                user_ids=user_id,
                content=content
            )
            logger.info(f"发送消息给用户 {user_id}")
            return True
        except WeChatClientException as e:
            logger.error(f"发送消息失败：{e}")
            return False

    def get_user_info(self, user_id: str) -> Optional[dict]:
        """
        获取用户信息

        Args:
            user_id: 用户 ID

        Returns:
            用户信息
        """
        try:
            return self.client.user.get(user_id)
        except WeChatClientException as e:
            logger.error(f"获取用户信息失败：{e}")
            return None

    def list_users(self, department_id: int = 1) -> list[dict]:
        """
        列出部门用户

        Args:
            department_id: 部门 ID

        Returns:
            用户列表
        """
        try:
            result = self.client.user.list(department_id)
            return result.get("userlist", [])
        except WeChatClientException as e:
            logger.error(f"列出用户失败：{e}")
            return []


# 工厂函数
def create_wechat_integration(
    corp_id: str,
    agent_secret: str,
    agent_id: int = 1000001
) -> Optional[WeChatIntegration]:
    """创建微信集成实例"""
    if WECHAT_AVAILABLE:
        return WeChatIntegration(corp_id, agent_secret, agent_id)
    return None
