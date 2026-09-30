#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI样式配置
定义应用程序的颜色、字体和样式
"""

# 颜色方案
COLORS = {
    # 主色调
    'primary': '#2563EB',      # 专业蓝
    'success': '#10B981',      # 成功绿
    'warning': '#F59E0B',      # 警告橙
    'error': '#EF4444',        # 错误红
    
    # 背景色
    'bg_main': '#F3F4F6',      # 主背景（浅灰）
    'bg_card': '#FFFFFF',      # 卡片背景（白色）
    'bg_border': '#D1D5DB',    # 边框色（中灰）
    
    # 文字色
    'text_title': '#111827',   # 标题（深灰）
    'text_body': '#374151',    # 正文（中深灰）
    'text_hint': '#6B7280',    # 辅助文字（浅灰）
}

# 字体配置
FONTS = {
    'family': 'Microsoft YaHei UI',
    'title': ('Microsoft YaHei UI', 18, 'bold'),
    'heading': ('Microsoft YaHei UI', 14, 'bold'),
    'body': ('Microsoft YaHei UI', 11),
    'small': ('Microsoft YaHei UI', 9),
}

# 窗口配置
WINDOW = {
    'title': '税金底稿自动填报系统',
    'min_width': 900,
    'min_height': 650,
    'default_width': 1024,
    'default_height': 768,
}

# 按钮样式
BUTTON_STYLES = {
    'primary': {
        'bg': COLORS['primary'],
        'fg': 'white',
        'font': FONTS['body'],
        'relief': 'flat',
        'cursor': 'hand2',
        'padx': 20,
        'pady': 8,
    },
    'secondary': {
        'bg': COLORS['bg_card'],
        'fg': COLORS['primary'],
        'font': FONTS['body'],
        'relief': 'solid',
        'borderwidth': 1,
        'cursor': 'hand2',
        'padx': 20,
        'pady': 8,
    },
    'success': {
        'bg': COLORS['success'],
        'fg': 'white',
        'font': FONTS['body'],
        'relief': 'flat',
        'cursor': 'hand2',
        'padx': 20,
        'pady': 8,
    },
}

# 导航样式
NAV_STYLES = {
    'button_width': 12,
    'button_height': 2,
    'active_bg': COLORS['primary'],
    'inactive_bg': COLORS['bg_card'],
    'active_fg': 'white',
    'inactive_fg': COLORS['text_body'],
}

# 间距配置
PADDING = {
    'small': 5,
    'medium': 10,
    'large': 20,
    'xlarge': 30,
}
