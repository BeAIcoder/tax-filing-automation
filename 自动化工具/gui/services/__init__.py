#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI服务层
提供导航、数据管理等核心服务
"""

from gui.services.navigation import NavigationService
from gui.services.data_manager import DataManager, AppData

__all__ = [
    'NavigationService',
    'DataManager',
    'AppData',
]