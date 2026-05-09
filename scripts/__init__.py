"""
Job Hunter - 全网职位猎手
帮助用户搜索、排序、保存招聘平台职位信息
核心：Firecrawl搜索 > 直接API > 模拟数据
"""

import sys
from pathlib import Path

_skill_dir = Path(__file__).parent
_scripts_dir = _skill_dir / "scripts"
if str(_scripts_dir) not in sys.path:
    sys.path.insert(0, str(_scripts_dir))

__version__ = "2.0.0"

__all__ = [
    "search_all_platforms", "search_platform", "search_specific_platform",
    "sort_jobs", "filter_jobs",
    "save_to_csv", "save_to_json", "save_to_excel",
    "firecrawl_search_all", "firecrawl_scrape_jobs", "firecrawl_get_job_detail",
    "set_firecrawl_api_key", "is_firecrawl_configured",
    "format_job_card", "format_search_result",
]


def __getattr__(name):
    _lazy_modules = {
        "search_all_platforms": ("search_jobs", "search_all_platforms"),
        "search_platform": ("search_jobs", "search_platform"),
        "search_specific_platform": ("search_jobs", "search_specific_platform"),
        "sort_jobs": ("sort_jobs", "sort_jobs"),
        "filter_jobs": ("sort_jobs", "filter_jobs"),
        "save_to_csv": ("save_jobs", "save_to_csv"),
        "save_to_json": ("save_jobs", "save_to_json"),
        "save_to_excel": ("save_jobs", "save_to_excel"),
        "firecrawl_search_all": ("firecrawl_search", "firecrawl_search_all"),
        "firecrawl_scrape_jobs": ("firecrawl_search", "firecrawl_scrape_jobs"),
        "firecrawl_get_job_detail": ("firecrawl_search", "firecrawl_get_job_detail"),
        "format_job_card": ("format_output", "format_job_card"),
        "format_search_result": ("format_output", "format_search_result"),
    }
    if name in _lazy_modules:
        import importlib
        mod_name, attr = _lazy_modules[name]
        mod = importlib.import_module(mod_name)
        return getattr(mod, attr)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def set_firecrawl_api_key(key: str):
    import firecrawl_search
    firecrawl_search.set_api_key(key)


def is_firecrawl_configured() -> bool:
    import firecrawl_search
    return firecrawl_search.is_configured()
