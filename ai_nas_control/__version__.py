"""
AI-NAS Upgrade System Version Information
"""

__version__ = "1.0.0"
__version_info__ = (1, 0, 0)

# 版本元数据
VERSION = __version__
VERSION_INFO = __version_info__

# 构建信息
BUILD_DATE = "2025-10-13"
BUILD_COMMIT = "initial-release"

# 兼容性信息
MIN_PYTHON_VERSION = "3.8"
MAX_PYTHON_VERSION = "3.12"

def get_version():
    """获取版本字符串"""
    return VERSION

def get_version_info():
    """获取版本元组"""
    return VERSION_INFO

def get_build_info():
    """获取构建信息"""
    return {
        "version": VERSION,
        "build_date": BUILD_DATE,
        "build_commit": BUILD_COMMIT,
        "min_python": MIN_PYTHON_VERSION,
        "max_python": MAX_PYTHON_VERSION,
    }
