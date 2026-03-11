"""数据目录初始化"""

from pathlib import Path


def init_data_directory() -> None:
    """初始化数据目录"""
    # 获取项目根目录
    project_root = Path(__file__).parent.parent

    # 创建必要的目录
    directories = [
        project_root / "data",
        project_root / "logs",
        project_root / ".cache",
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        # 创建.gitkeep 文件
        gitkeep = directory / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.touch()

    print("数据目录初始化完成")


if __name__ == "__main__":
    init_data_directory()
