#!/usr/bin/env python3
"""
Git 历史密钥清理脚本

用途：从 git 历史中彻底移除已泄露的 .env 文件和密钥内容。
执行前请确保已备份仓库，且已轮换所有泄露的凭证。

使用方式（三选一）：

方法1 — git filter-repo（推荐，需安装: pip install git-filter-repo）
    git filter-repo --invert-paths --path newapi/.env

方法2 — BFG Repo Cleaner（需 Java 运行环境）
    java -jar bfg.jar --delete-files .env
    git reflog expire --expire=now --all
    git gc --prune=now --aggressive

方法3 — git filter-branch（内置但较慢）
    git filter-branch --force --index-filter \
        "git rm --cached --ignore-unmatch newapi/.env" \
        --prune-empty --tag-name-filter cat -- --all

清理后必做：
1. 轮换所有已泄露的密码和密钥：
   - POSTGRES_PASSWORD
   - SESSION_SECRET
   - CRYPTO_SECRET
2. 强制推送到远程：git push origin --force --all
3. 通知所有协作者重新 clone 仓库
"""

import subprocess
import sys
from pathlib import Path


def check_leaked_secrets():
    repo_root = Path(__file__).parent
    env_path = repo_root / "newapi" / ".env"

    print("=" * 60)
    print("Git 历史密钥安全检查")
    print("=" * 60)

    if not env_path.exists():
        print("\n[INFO] newapi/.env 不存在，跳过当前文件检查")
    else:
        content = env_path.read_text(encoding="utf-8")
        dangerous_patterns = [
            ("CHANGE_ME", "占位符（安全）"),
            ("P@ssw0rd", "真实密码（危险！）"),
            ("sK8xT2mQ", "真实 SESSION_SECRET（危险！）"),
            ("Xm7wD2kP", "真实 CRYPTO_SECRET（危险！）"),
        ]
        print("\n[检查] 当前 .env 文件内容：")
        for pattern, desc in dangerous_patterns:
            found = pattern in content
            status = "❌ 发现" if found and "CHANGE_ME" not in pattern else ("✅ 安全" if "CHANGE_ME" in pattern and found else "— 不存在")
            print(f"  {pattern[:8]}... → {status} ({desc})")

    print("\n[检查] Git 历史中的 .env 记录：")
    try:
        result = subprocess.run(
            ["git", "log", "--all", "--oneline", "--", "newapi/.env"],
            capture_output=True, text=True, cwd=str(repo_root), timeout=10,
        )
        if result.stdout.strip():
            lines = result.stdout.strip().split("\n")
            print(f"  ⚠️  发现 {len(lines)} 条历史提交记录包含 .env")
            for line in lines[:5]:
                print(f"    {line}")
            if len(lines) > 5:
                print(f"    ... 共 {len(lines)} 条")
        else:
            print("  ✅ 历史中无 .env 记录")
    except Exception as e:
        print(f"  ⚠️  无法检查 git 历史: {e}")

    print("\n" + "=" * 60)
    print("清理建议：")
    print("  1. 轮换密码：修改 newapi/.env 中的所有 CHANGE_ME 值")
    print("  2. 清理历史：运行本文件顶部的 git filter-repo 命令")
    print("  3. 强制推送：git push origin --force --all")
    print("=" * 60)


if __name__ == "__main__":
    check_leaked_secrets()
