#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导航服务
管理页面导航和历史记录
"""

from typing import Dict, Callable, Optional, List, Any


class NavigationService:
    """导航服务

    负责管理应用内的页面导航和历史记录
    """

    def __init__(self, app: 'TaxApplication'):
        """
        初始化导航服务

        Args:
            app: 应用实例
        """
        self.app = app
        self.history: List[str] = []
        self.current_frame: Optional[str] = None
        self.frame_registry: Dict[str, Callable] = {}
        self._navigation_callbacks: List[Callable] = []

    def register_frame(self, frame_id: str, show_method: Callable):
        """注册页面

        Args:
            frame_id: 页面标识符
            show_method: 显示页面的方法
        """
        self.frame_registry[frame_id] = show_method

    def navigate_to(self, frame_id: str, **kwargs):
        """导航到指定页面

        Args:
            frame_id: 页面标识符
            **kwargs: 传递给页面的额外参数
        """
        if frame_id not in self.frame_registry:
            return

        # 记录历史
        if self.current_frame and self.current_frame != frame_id:
            self.history.append(self.current_frame)

        self.current_frame = frame_id

        # 更新导航状态
        self.app._update_nav_selection(frame_id)

        # 显示目标页面
        show_method = self.frame_registry[frame_id]
        show_method(**kwargs)

        # 通知回调
        self._notify_navigation(frame_id)

    def go_back(self):
        """返回上一页"""
        if self.history:
            prev_frame = self.history.pop()
            self.navigate_to(prev_frame)

    def can_go_back(self) -> bool:
        """是否可以返回"""
        return len(self.history) > 0

    def get_history(self) -> List[str]:
        """获取导航历史"""
        return self.history.copy()

    def clear_history(self):
        """清空导航历史"""
        self.history = []

    def on_navigation(self, callback: Callable):
        """注册导航回调

        Args:
            callback: 回调函数，签名：callback(frame_id: str)
        """
        self._navigation_callbacks.append(callback)

    def _notify_navigation(self, frame_id: str):
        """通知导航事件"""
        for callback in self._navigation_callbacks:
            try:
                callback(frame_id)
            except Exception:
                pass


class PageState:
    """页面状态管理"""

    def __init__(self, frame_id: str):
        self.frame_id = frame_id
        self.data: Dict[str, Any] = {}
        self.is_loaded = False

    def save_state(self, key: str, value: Any):
        """保存状态"""
        self.data[key] = value

    def get_state(self, key: str, default=None) -> Any:
        """获取状态"""
        return self.data.get(key, default)

    def clear_state(self):
        """清空状态"""
        self.data = {}


class PageStateManager:
    """页面状态管理器"""

    def __init__(self):
        self.states: Dict[str, PageState] = {}

    def get_state(self, frame_id: str) -> PageState:
        """获取页面状态"""
        if frame_id not in self.states:
            self.states[frame_id] = PageState(frame_id)
        return self.states[frame_id]

    def save_data(self, frame_id: str, key: str, value: Any):
        """保存页面数据"""
        state = self.get_state(frame_id)
        state.save_state(key, value)

    def get_data(self, frame_id: str, key: str, default=None) -> Any:
        """获取页面数据"""
        state = self.get_state(frame_id)
        return state.get_state(key, default)

    def mark_loaded(self, frame_id: str):
        """标记页面已加载"""
        state = self.get_state(frame_id)
        state.is_loaded = True

    def is_loaded(self, frame_id: str) -> bool:
        """检查页面是否已加载"""
        state = self.get_state(frame_id)
        return state.is_loaded

    def clear(self, frame_id: str = None):
        """清空页面状态"""
        if frame_id:
            if frame_id in self.states:
                self.states[frame_id].clear_state()
        else:
            for state in self.states.values():
                state.clear_state()