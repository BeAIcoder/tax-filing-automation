"""版本管理模块"""

VERSION = (1, 0, 0)
VERSION_STRING = ".".join(str(v) for v in VERSION)
BUILD_DATE = "2026-05-02"
APP_NAME = "税金底稿自动填报"


def get_version_info():
    """获取完整的版本信息"""
    return {
        "version": VERSION_STRING,
        "build_date": BUILD_DATE,
        "app_name": APP_NAME,
    }


def get_version_string():
    """获取版本字符串"""
    return f"{APP_NAME} v{VERSION_STRING}"
