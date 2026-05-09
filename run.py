#!/usr/bin/env python3
"""
Job Hunter 虚拟环境启动器
使用方法：
  cd ~/.job-hunter
  python run.py

首次运行会自动创建虚拟环境并安装依赖
"""

import sys
import os
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.absolute()
VENV_DIR = SCRIPT_DIR / ".venv"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe" if os.name == "nt" else VENV_DIR / "bin" / "python"

REQUIREMENTS = [
    "requests>=2.28.0",
    "beautifulsoup4>=4.11.0",
]


def create_venv():
    """创建虚拟环境并安装依赖"""
    if not VENV_DIR.exists():
        print("📦 首次运行，正在创建虚拟环境...")
        subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
        print("✅ 虚拟环境创建完成")

    print("📥 安装核心依赖...")
    subprocess.run([
        str(VENV_PYTHON), "-m", "pip", "install", "-U", "pip"
    ], check=True)
    subprocess.run([
        str(VENV_PYTHON), "-m", "pip", "install"
    ] + REQUIREMENTS, check=True)
    print("✅ 依赖安装完成")


def run_search(keyword: str, city: str):
    """执行搜索"""
    import json
    safe_kw = json.dumps(keyword)
    safe_ct = json.dumps(city)
    script_content = f'''
import sys, json
sys.path.insert(0, r"{_scripts_dir}")
import search_jobs
import format_output

kw = {safe_kw}
ct = {safe_ct}

print(f"正在搜索: {{kw}} @ {{ct}}...")
print()

result = search_jobs.search_all_platforms(
    keyword=kw,
    city=ct,
    limit=10
)

output = format_output.format_search_result(result, kw, ct)
print(output)
'''

    # 保存临时脚本
    temp_script = SCRIPT_DIR / "_temp_search.py"
    with open(temp_script, 'w', encoding='utf-8') as f:
        f.write(script_content)

    # 在虚拟环境中执行
    cmd = [str(VENV_PYTHON), str(temp_script)]

    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ 搜索失败: {e}")
    finally:
        # 删除临时脚本
        if temp_script.exists():
            temp_script.unlink()


def main():
    print("=" * 50)
    print("  Job Hunter - 求职助手")
    print("=" * 50)
    print()

    # 检查虚拟环境
    if not VENV_PYTHON.exists():
        create_venv()

    print("✅ 环境就绪")
    print()
    print("💡 使用方法：")
    print("   python run.py search 通信工程师 北京")
    print("   python run.py --help")
    print()

    # 如果有命令行参数，执行相应操作
    if len(sys.argv) > 1:
        cmd = sys.argv[1]

        if cmd == "search":
            keyword = sys.argv[2] if len(sys.argv) > 2 else ""
            city = sys.argv[3] if len(sys.argv) > 3 else ""
            if keyword and city:
                run_search(keyword, city)
            else:
                print("用法: python run.py search <关键词> <城市>")

        elif cmd == "--help":
            print("""
可用命令：
  python run.py search <关键词> <城市>  搜索职位
  python run.py setup                      设置环境
  python run.py --help                    显示帮助
            """)

        elif cmd == "setup":
            create_venv()


# 全局变量供run_search使用
_scripts_dir = str(SCRIPT_DIR / "scripts")


if __name__ == "__main__":
    main()
