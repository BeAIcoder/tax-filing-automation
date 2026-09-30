# -*- coding: utf-8 -*-
"""
资源路径处理工具
解决PyInstaller打包后的路径问题

使用方法:
    from utils.resource_path import get_resource_path, get_config_path
    
    # 获取资源文件路径
    config_path = get_resource_path('config/tax_config.json')
    
    # 获取配置文件路径
    config_path = get_config_path('tax_config.json')
    
    # 获取模板文件路径
    template_path = get_template_path('底稿模板.xlsx')
"""

import os
import sys
from pathlib import Path


def get_resource_path(relative_path: str) -> str:
    """
    获取资源文件的绝对路径
    
    在开发环境中，返回源码目录的路径
    在打包后的EXE中，返回临时解压目录的路径
    
    Args:
        relative_path: 相对路径（相对于项目根目录）
        
    Returns:
        str: 绝对路径
        
    Example:
        >>> config_path = get_resource_path('config/tax_config.json')
        >>> print(config_path)
        '/path/to/project/config/tax_config.json'  # 开发环境
        'C:/Users/.../AppData/Local/Temp/_MEIxxxx/config/tax_config.json'  # 打包后
    """
    # 判断是否在打包环境中
    if getattr(sys, 'frozen', False):
        # 打包后的EXE
        # sys._MEIPASS是PyInstaller解压的临时目录
        base_path = Path(sys._MEIPASS)
    else:
        # 开发环境
        # 使用源码目录
        base_path = Path(__file__).parent.parent
    
    return str(base_path / relative_path)


def get_base_dir() -> str:
    """
    获取程序基础目录
    
    在开发环境中，返回源码根目录
    在打包后的EXE中，返回EXE所在目录
    
    Returns:
        str: 基础目录路径
        
    Example:
        >>> base_dir = get_base_dir()
        >>> print(base_dir)
        '/path/to/project'  # 开发环境
        'C:/Program Files/税金底稿自动填报'  # 打包后
    """
    if getattr(sys, 'frozen', False):
        # 打包后：EXE所在目录
        return str(Path(sys.executable).parent)
    else:
        # 开发环境：源码根目录
        return str(Path(__file__).parent.parent)


def get_config_path(config_name: str = 'tax_config.json') -> str:
    """
    获取配置文件路径
    
    Args:
        config_name: 配置文件名（默认: tax_config.json）
        
    Returns:
        str: 配置文件绝对路径
        
    Example:
        >>> config_path = get_config_path()
        >>> print(config_path)
        '/path/to/project/config/tax_config.json'
    """
    return get_resource_path(f'config/{config_name}')


def get_template_path(template_name: str) -> str:
    """
    获取模板文件路径
    
    Args:
        template_name: 模板文件名
        
    Returns:
        str: 模板文件绝对路径
        
    Example:
        >>> template_path = get_template_path('底稿模板.xlsx')
        >>> print(template_path)
        '/path/to/project/templates/底稿模板.xlsx'
    """
    return get_resource_path(f'templates/{template_name}')


def get_output_dir(output_subdir: str = '生成的底稿') -> str:
    """
    获取输出目录路径
    
    Args:
        output_subdir: 输出子目录名（默认: 生成的底稿）
        
    Returns:
        str: 输出目录绝对路径
        
    Example:
        >>> output_dir = get_output_dir()
        >>> print(output_dir)
        '/path/to/project/生成的底稿'
        
        >>> output_dir = get_output_dir('自定义输出')
        >>> print(output_dir)
        '/path/to/project/自定义输出'
    """
    base_dir = get_base_dir()
    output_dir = Path(base_dir) / output_subdir
    
    # 确保目录存在
    output_dir.mkdir(parents=True, exist_ok=True)
    
    return str(output_dir)


def get_data_file_path(file_path: str) -> str:
    """
    获取数据文件路径（支持相对路径和绝对路径）
    
    如果是相对路径，会依次在以下位置查找：
    1. 当前工作目录
    2. 打包后的临时目录（如果已打包）
    3. EXE所在目录（如果已打包）
    4. 源码根目录
    
    Args:
        file_path: 文件路径（相对或绝对）
        
    Returns:
        str: 文件绝对路径
        
    Raises:
        FileNotFoundError: 文件不存在
        
    Example:
        >>> path = get_data_file_path('data/test.xlsx')
        >>> print(path)
        '/path/to/project/data/test.xlsx'
    """
    path = Path(file_path)
    
    # 如果是绝对路径，直接返回
    if path.is_absolute():
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")
        return str(path)
    
    # 相对路径：依次在多个位置查找
    search_paths = []
    
    # 1. 当前工作目录
    search_paths.append(Path.cwd() / file_path)
    
    # 2. 打包后的临时目录
    if getattr(sys, 'frozen', False):
        search_paths.append(Path(sys._MEIPASS) / file_path)
        # 3. EXE所在目录
        search_paths.append(Path(sys.executable).parent / file_path)
    
    # 4. 源码根目录
    search_paths.append(Path(__file__).parent.parent / file_path)
    
    # 查找第一个存在的路径
    for search_path in search_paths:
        if search_path.exists():
            return str(search_path.resolve())
    
    # 未找到文件
    raise FileNotFoundError(
        f"文件不存在: {file_path}\n"
        f"已搜索以下位置:\n" + 
        "\n".join(f"  - {p}" for p in search_paths)
    )


# 测试代码
if __name__ == '__main__':
    print("资源路径处理工具 - 测试")
    print("=" * 60)
    
    # 测试各种路径获取
    print(f"基础目录: {get_base_dir()}")
    print(f"配置文件路径: {get_config_path()}")
    print(f"输出目录: {get_output_dir()}")
    
    # 测试打包环境检测
    if getattr(sys, 'frozen', False):
        print("\n当前环境: 打包后的EXE")
        print(f"临时目录: {sys._MEIPASS}")
        print(f"EXE路径: {sys.executable}")
    else:
        print("\n当前环境: 开发环境")
    
    print("\n测试完成！")
