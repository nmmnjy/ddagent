"""DDAgent 测试套件"""

import pytest
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def run_tests():
    """运行所有测试"""
    pytest.main([
        str(Path(__file__).parent),
        "-v",
        "--tb=short",
        "-x"
    ])


if __name__ == "__main__":
    run_tests()
