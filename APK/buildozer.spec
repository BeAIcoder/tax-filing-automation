[app]

# 应用标题
title = 税金底稿自动填报

# 包名
package.name = taxworksheet

# 包域名
package.domain = com.taxworksheet

# 源代码目录
source.dir = .

# 包含的文件扩展名
source.include_exts = py,png,jpg,kv,atlas,json,xlsx,ttc,txt

# 包含的目录
source.include_patterns = assets/*,templates/*,config/*,tax_core/*

# 排除的目录
source.exclude_dirs = tests, bin, venv, __pycache__, .git

# 版本号
version = 1.0.0

# 依赖库
requirements = python3==3.11.6,kivy==2.3.0,openpyxl,python-dateutil,plyer,Pillow

# Android 权限
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,INTERNET

# Android API 版本
android.api = 33

# 最低 API 版本
android.minapi = 29

# 目标 API 版本
android.targetapi = 33

# 允许备份
android.allow_backup = True

# 架构支持
android.arch = arm64-v8a

# 屏幕方向
orientation = portrait

# 全屏模式
fullscreen = 0

# 应用图标
icon.filename = %(source.dir)s/assets/icons/icon.png

# 启动画面颜色
android.presplash_color = #2563EB

# Logcat 过滤器
android.logcat_filters = *:S python:D

# 禁用 Gradle 守护进程（CI环境建议）
android.disable_gradle_daemon = 1

# 启用 AndroidX
android.enable_androidx = True

# 签名配置（发布时填写）
# android.release_artifact = apk
# android.signing.properties = %(source.dir)s/keystore.properties

[buildozer]

# 日志级别
log_level = 2

# 是否在 root 用户下警告
warn_on_root = 1

# 构建目录
build_dir = ./.buildozer

# 二进制输出目录
bin_dir = ./bin
