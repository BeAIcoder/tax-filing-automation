# -*- mode: python ; coding: utf-8 -*-
"""
税金底稿自动填报系统 - PyInstaller打包配置
简化版
"""
import os
import sys

# 项目根目录
project_root = os.path.dirname(os.path.abspath(__file__))

block_cipher = None

# 数据文件 - 配置文件和模板
datas = [
    (os.path.join(project_root, 'config'), 'config'),
    (os.path.join(project_root, 'templates'), 'templates'),
]

# 隐式导入
hiddenimports = [
    'core',
    'core.tax_calculator',
    'core.tax_adjustment',
    'core.excel_cleaner',
    'core.fill_worksheet',
    'core.config_manager',
    'core.exceptions',
    'utils',
    'utils.helpers',
    'utils.resource_path',
    'gui',
    'openpyxl',
    'openpyxl.cell',
    'openpyxl.styles',
    'openpyxl.utils',
    'openpyxl.workbook',
    'openpyxl.worksheet',
]

# 分析
a = Analysis(
    [os.path.join(project_root, 'main.py')],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# PYZ
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# EXE
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='税金底稿自动填报',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # GUI程序，不显示控制台
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=False,
)
