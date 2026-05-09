# -*- coding: utf-8 -*-
"""
Job Hunter - 依赖自动配置脚本
运行此脚本后会自动设置Python路径
"""

import sys
import os
from pathlib import Path

# 获取当前目录
SKILL_DIR = Path(__file__).parent.absolute()

# 本地依赖目录
LOCAL_LIB = SKILL_DIR / "lib"

# 虚拟环境目录
VENV_DIR = SKILL_DIR / ".venv"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe" if os.name == "nt" else VENV_DIR / "bin" / "python"

# 检查并加载依赖
def setup_environment():
    """设置Python环境"""
    
    # 1. 如果有虚拟环境，优先使用
    if VENV_PYTHON.exists():
        print(f"✅ 检测到虚拟环境: {VENV_DIR}")
        return str(VENV_DIR / "Lib" / "site-packages")
    
    # 2. 检查本地lib目录
    if LOCAL_LIB.exists():
        libs = list(LOCAL_LIB.glob("*"))
        if libs:
            print(f"✅ 检测到本地依赖目录: {LOCAL_LIB}")
            return str(LOCAL_LIB)
    
    # 3. 返回None，让系统Python处理
    print("⚠️ 未检测到本地依赖，将使用系统Python")
    return None


def install_dependencies():
    """安装依赖到本地目录"""
    if not LOCAL_LIB.exists():
        LOCAL_LIB.mkdir(parents=True, exist_ok=True)
    
    print(f"📥 正在安装依赖到 {LOCAL_LIB}...")
    
    import subprocess
    
    packages = [
        "requests>=2.28.0",
        "beautifulsoup4>=4.11.0", 
        "pandas>=1.4.0",
        "geopy>=2.3.0",
    ]
    
    try:
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", "-t", str(LOCAL_LIB)
        ] + packages, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ 依赖安装成功！")
            return True
        else:
            print(f"❌ 安装失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 安装出错: {e}")
        return False


def ensure_dependencies():
    """确保依赖已安装"""
    # 检查是否已有依赖
    required_packages = ["requests", "bs4", "pandas", "geopy"]
    missing = []
    
    for pkg in required_packages:
        try:
            __import__(pkg.replace("-", "_"))
        except ImportError:
            missing.append(pkg)
    
    if missing:
        print(f"⚠️ 缺少依赖: {', '.join(missing)}")
        return install_dependencies()
    else:
        print("✅ 所有依赖已就绪")
        return True


# 自动设置
_site_packages = setup_environment()
if _site_packages:
    if _site_packages not in sys.path:
        sys.path.insert(0, _site_packages)


# 导出便捷函数
def run_search(keyword: str, city: str, **kwargs):
    """快捷搜索函数"""
    from scripts.search_jobs import search_all_platforms
    from scripts.format_output import format_search_result
    from scripts.format_output import format_job_list_with_urls
    
    result = search_all_platforms(
        keyword=keyword,
        city=city,
        **kwargs
    )
    return result


def setup():
    """手动设置依赖"""
    ensure_dependencies()


if __name__ == "__main__":
    print("=" * 50)
    print("  Job Hunter 依赖配置")
    print("=" * 50)
    print()
    
    setup()
    
    print()
    print("💡 使用方法:")
    print("   import job_hunter")
    print("   job_hunter.run_search('通信工程师', '北京')")
