# -*- mode: python ; coding: utf-8 -*-
"""
税金底稿自动填报系统 - PyInstaller配置文件
单文件打包版本

使用方法:
    pyinstaller tax_worksheet.spec
    
或使用打包脚本:
    build_exe.bat
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None
project_root = os.path.abspath(globals().get('SPECPATH', os.getcwd()))
gui_entry = os.path.join(project_root, 'gui', 'app.py')

# ========== 收集数据文件 ==========
# 配置文件和模板文件
datas = [
    (os.path.join(project_root, 'config', 'tax_config.json'), 'config'),  # 配置文件
    (os.path.join(project_root, 'templates'), 'templates'),               # 模板目录
]

# 收集openpyxl的数据文件
try:
    datas += collect_data_files('openpyxl')
except:
    pass

# 收集TCL/TK库（用于GUI）
if sys.platform == 'win32':
    tcl_path = os.path.join(sys.prefix, 'tcl')
    if os.path.exists(tcl_path):
        datas.append((os.path.join(tcl_path, 'tcl8.6'), 'tcl'))
        datas.append((os.path.join(tcl_path, 'tk8.6'), 'tk'))

# ========== 隐式导入 ==========
hiddenimports = [
    # 核心模块
    'core',
    'core.tax_calculator',
    'core.tax_adjustment',
    'core.excel_cleaner',
    'core.fill_worksheet',
    'core.config_manager',
    'core.exceptions',
    
    # 工具模块
    'utils',
    'utils.helpers',
    'utils.resource_path',
    
    # GUI模块
    'gui',
    'gui.app',
    'gui.styles',
    
    # openpyxl相关模块
    'openpyxl',
    'openpyxl.cell',
    'openpyxl.styles',
    'openpyxl.utils',
    'openpyxl.workbook',
    'openpyxl.worksheet',
    'openpyxl.xml',
    'openpyxl.xml.functions',
    'openpyxl.reader',
    'openpyxl.reader.excel',
    'openpyxl.writer',
    'openpyxl.writer.excel',
    'openpyxl.packaging',
    'openpyxl.packaging.manifest',
    'et_xmlfile',
    
    # Python标准库
    'decimal',
    'json',
    'pathlib',
    'logging',
    'logging.handlers',
    'datetime',
    'typing',
    'collections',
    'functools',
    'itertools',
    
    # GUI相关
    'tkinter',
    'tkinter.filedialog',
    'tkinter.messagebox',
    'tkinter.ttk',
    'tkinter.font',
    'tkinter.constants',
]

# 收集openpyxl的所有子模块
try:
    hiddenimports += collect_submodules('openpyxl')
except:
    pass

try:
    hiddenimports += collect_submodules('gui')
except:
    pass

# ========== 分析配置 ==========
a = Analysis(
    [gui_entry],  # GUI 主入口文件
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除不需要的大型库
        'matplotlib',
        'numpy',
        'pandas',
        'PIL',
        'scipy',
        'IPython',
        'jupyter',
        'notebook',
        'pytest',
        'sphinx',
        'docutils',
        'pydoc',
        'unittest',
        'test',
        'tests',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# ========== PYZ压缩包 ==========
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ========== EXE配置 ==========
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
    upx=True,  # 使用UPX压缩（如果可用）
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口（GUI程序）
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='resources/icon.ico',  # 图标文件（如果存在）
    # version='version_info.txt',  # 版本信息文件（如果存在）
    uac_admin=False,  # 不需要管理员权限
)

# ========== 说明 ==========
# 打包后的文件结构：
# 
# dist/
# └── 税金底稿自动填报.exe  (单文件，包含所有依赖)
#
# 运行时临时解压目录结构：
# _MEIxxxxxx/
# ├── config/
# │   └── tax_config.json
# ├── templates/
# │   └── ...
# ├── tcl/  (GUI库)
# ├── tk/   (GUI库)
# └── openpyxl相关文件
