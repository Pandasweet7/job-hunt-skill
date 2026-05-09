"""
共享常量和工具函数
消除跨模块DRY违规
"""

import re
import logging
import json
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime

logger = logging.getLogger("job-hunter")

MAX_DESCRIPTION_LENGTH = 500

MARKDOWN_SCAN_WINDOW = 25
MIN_FUZZY_MATCH_LENGTH = 4
API_PAGE_SIZE = 20
API_TIMEOUT = 15
DETAIL_WAIT_MS = 3000
DETAIL_TIMEOUT = 30

FAKE_URL_INDICATORS = [
    '123456789', '987654321', '00000000', 'example.com', 'xxx',
    'abc_', 'xyz_', 'test_', 'sample_', 'demo_',
]

PLATFORMS = {
    "zhaopin": {
        "name": "智联招聘",
        "search_url": "https://sou.zhaopin.com/?jl={city_code}&kw={keyword}",
        "api_url": "https://fe-api.zhaopin.com/c/i/sou",
        "city_codes": {
            "北京": "530", "上海": "538", "深圳": "765", "广州": "763",
            "杭州": "653", "成都": "801", "武汉": "736", "西安": "854",
            "南京": "635", "重庆": "854", "天津": "531", "苏州": "636",
            "长沙": "749", "郑州": "719", "香港": "530", "澳门": "530",
        },
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://sou.zhaopin.com/"
        }
    },
    "liepin": {
        "name": "猎聘",
        "search_url": "https://www.liepin.com/zhaopin/?key={keyword}&city={city_code}&currentPage=0&pageSize=20",
        "api_url": "https://www.liepin.com/api/job/search",
        "city_codes": {
            "北京": "410", "上海": "310", "深圳": "280", "广州": "240",
            "杭州": "380", "成都": "270", "武汉": "170", "西安": "040",
            "南京": "630", "重庆": "040", "香港": "410", "澳门": "410",
        },
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.liepin.com/"
        }
    },
}

SOURCE_EMOJI = {"zhaopin": "📑", "liepin": "🎯"}
SOURCE_NAME_MAP = {"zhaopin": "智联招聘", "liepin": "猎聘"}

BASE_DATA_DIR = Path.home() / ".job-hunter"


def get_data_dir(subdir: str) -> Path:
    d = BASE_DATA_DIR / subdir
    d.mkdir(parents=True, exist_ok=True)
    return d


def extract_salary_number(salary_str: str) -> int:
    if not salary_str or salary_str in ["面议", "薪资面议"]:
        return 0
    patterns = [
        (r'(\d+)[kK][-~到](\d+)[kK]', lambda m: (int(m.group(1)) + int(m.group(2))) * 500),
        (r'(\d+)[-~到](\d+)[kK]', lambda m: (int(m.group(1)) + int(m.group(2))) * 500),
        (r'(\d+)[kK]', lambda m: int(m.group(1)) * 1000),
        (r'(\d+)[-~到](\d+)', lambda m: (int(m.group(1)) + int(m.group(2))) // 2),
    ]
    for pattern, calc in patterns:
        match = re.search(pattern, salary_str, re.IGNORECASE)
        if match:
            try:
                return calc(match)
            except (ValueError, ZeroDivisionError):
                pass
    numbers = re.findall(r'\d+', salary_str)
    return int(numbers[0]) if numbers else 0


def build_job_dict(platform: str, city: str, title: str = "", company: str = "",
                   salary: str = "面议", district: str = "", experience: str = "",
                   education: str = "", tags: Optional[List[str]] = None,
                   url: str = "", description: str = "", publish_date: str = "",
                   company_size: str = "", company_type: str = "") -> Dict:
    job = {
        "source": platform,
        "sourceName": PLATFORMS.get(platform, {}).get("name", platform),
        "title": title,
        "company": company,
        "salary": salary,
        "city": city,
        "district": district,
        "location": f"{city}{district}",
        "experience": experience,
        "education": education,
        "tags": tags or [],
        "publishDate": publish_date,
        "url": url,
        "description": description[:MAX_DESCRIPTION_LENGTH] if description else "",
        "companySize": company_size,
        "companyType": company_type,
    }
    job["salaryNum"] = extract_salary_number(salary)
    job["distance"] = 0
    job["relevanceScore"] = 0
    return job


def load_json_file(filepath: Path, data_key: str) -> List[Dict]:
    if not filepath.exists():
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return []
        items = data.get(data_key, [])
        if not isinstance(items, list):
            return []
        return [item for item in items if isinstance(item, dict)]
    except (json.JSONDecodeError, ValueError, TypeError) as e:
        logger.error(f"加载文件失败 {filepath}: {e}")
        return []


def save_json_file(filepath: Path, data_key: str, items: List[Dict], **extra_fields) -> None:
    data = {
        "version": "1.0",
        "updated_at": datetime.now().isoformat(),
        data_key: items,
        **extra_fields,
    }
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
