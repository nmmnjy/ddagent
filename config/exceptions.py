"""DDAgent 自定义异常"""


class DDAgentException(Exception):
    """DDAgent 基础异常"""
    pass


class ModelException(DDAgentException):
    """模型相关异常"""
    pass


class ToolException(DDAgentException):
    """工具执行异常"""
    pass


class BrowserException(DDAgentException):
    """浏览器自动化异常"""
    pass


class DatabaseException(DDAgentException):
    """数据库操作异常"""
    pass


class ConfigException(DDAgentException):
    """配置相关异常"""
    pass
