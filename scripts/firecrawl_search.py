"""
Firecrawl 搜索模块
使用 Firecrawl API 从各招聘平台搜索职位信息
支持结构化数据提取（JSON Schema）
"""

import os
import re
import time
import random
import logging
import requests as http_requests
from typing import List, Dict, Optional
from pathlib import Path
from common import (
    MAX_DESCRIPTION_LENGTH, MARKDOWN_SCAN_WINDOW, MIN_FUZZY_MATCH_LENGTH,
    DETAIL_WAIT_MS, DETAIL_TIMEOUT, FAKE_URL_INDICATORS,
    PLATFORMS, extract_salary_number, build_job_dict, get_data_dir,
)

logger = logging.getLogger("job-hunter")


FIRECRAWL_API_BASE = "https://api.firecrawl.dev/v1"
DEFAULT_WAIT_MS = 8000
FALLBACK_WAIT_MS = 5000

CONFIG_DIR = get_data_dir("config")
API_KEY_FILE = CONFIG_DIR / "firecrawl_api_key.txt"


def get_api_key() -> str:
    if os.environ.get("FIRECRAWL_API_KEY"):
        return os.environ["FIRECRAWL_API_KEY"]
    if API_KEY_FILE.exists():
        key = API_KEY_FILE.read_text().strip()
        if key:
            return key
    return ""


def set_api_key(key: str):
    API_KEY_FILE.write_text(key.strip())
    try:
        API_KEY_FILE.chmod(0o600)
    except (OSError, AttributeError):
        logger.debug("chmod 跳过（当前系统不支持）")


def is_configured() -> bool:
    return bool(get_api_key())


PLATFORM_URLS = PLATFORMS

# 职位列表 JSON Schema
JOB_LIST_SCHEMA = {
    "type": "object",
    "properties": {
        "jobs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "description": "职位名称"},
                    "company_name": {"type": "string", "description": "公司名称"},
                    "salary": {"type": "string", "description": "薪资范围，如 15k-30k"},
                    "location": {"type": "string", "description": "工作地点/区域"},
                    "experience": {"type": "string", "description": "经验要求"},
                    "education": {"type": "string", "description": "学历要求"},
                    "job_description": {"type": "string", "description": "职位描述摘要"},
                    "company_size": {"type": "string", "description": "公司规模"},
                    "company_type": {"type": "string", "description": "公司类型/行业"},
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "职位标签/福利"
                    },
                    "url": {"type": "string", "description": "职位详情页完整URL链接，必须是完整的https链接"},
                    "publish_date": {"type": "string", "description": "发布日期"},
                }
            }
        }
    }
}


def _get_city_code(platform: str, city: str) -> str:
    platform_config = PLATFORM_URLS.get(platform, {})
    city_codes = platform_config.get("city_codes", {})
    return city_codes.get(city, city)


def _build_search_url(platform: str, keyword: str, city: str) -> str:
    config = PLATFORM_URLS.get(platform)
    if not config:
        return ""
    city_code = _get_city_code(platform, city)
    url = config["search_url"].format(
        keyword=http_requests.utils.quote(keyword),
        city_code=city_code,
        city=http_requests.utils.quote(city)
    )
    return url


def firecrawl_scrape_jobs(
    platform: str,
    keyword: str,
    city: str,
    api_key: Optional[str] = None,
    timeout: int = 90
) -> List[Dict]:
    """
    使用 Firecrawl Scrape API 从单个平台搜索职位

    Args:
        platform: 平台标识
        keyword: 搜索关键词
        city: 城市
        api_key: Firecrawl API Key
        timeout: 超时秒数

    Returns:
        职位列表
    """
    key = api_key or get_api_key()
    if not key:
        logger.warning("Firecrawl API Key 未配置，请运行 set_api_key('your-key')")
        return []

    url = _build_search_url(platform, keyword, city)
    if not url:
        return []

    platform_name = PLATFORM_URLS.get(platform, {}).get("name", platform)
    logger.info(f"Firecrawl 正在抓取 {platform_name}: {url}")

    payload = {
        "url": url,
        "formats": ["json"],
        "jsonOptions": {
            "schema": JOB_LIST_SCHEMA,
            "prompt": f"Extract job listings from this recruitment page. Each job MUST include: job title, company name, salary range, location/district, experience requirement, education requirement, and the FULL detail page URL (complete https URL). Also extract any tags/benefits. This is from {platform_name} ({platform}). Do NOT extract navigation links, category links, or non-job items."
        },
        "waitFor": DEFAULT_WAIT_MS,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}"
    }

    try:
        response = http_requests.post(
            f"{FIRECRAWL_API_BASE}/scrape",
            json=payload,
            headers=headers,
            timeout=timeout,
            verify=True
        )

        if response.status_code == 200:
            data = response.json()
            extracted = data.get("data", {}).get("json", {})
            raw_jobs = extracted.get("jobs", [])

            if not raw_jobs:
                markdown_data = data.get("data", {}).get("markdown", "")
                if markdown_data:
                    raw_jobs = _parse_jobs_from_markdown(markdown_data, platform, keyword, city)

            jobs = [_normalize_job(job, platform, city) for job in raw_jobs if _is_valid_job(job)]

            jobs_needing_urls = [j for j in jobs if not j.get("url")]
            if jobs_needing_urls:
                markdown_data = data.get("data", {}).get("markdown", "")
                if not markdown_data:
                    markdown_data = _fetch_markdown_only(url, key, platform_name, timeout)
                if markdown_data:
                    md_jobs = _parse_jobs_from_markdown(markdown_data, platform, keyword, city)
                    md_jobs = [_normalize_job(j, platform, city) for j in md_jobs if _is_valid_job(j)]
                    for job in jobs:
                        if not job.get("url"):
                            for md_job in md_jobs:
                                if md_job.get("url") and _fuzzy_match_job(job, md_job):
                                    job["url"] = md_job["url"]
                                    break

            logger.info(f"{platform_name}: 获取到 {len(jobs)} 个职位")
            return jobs
        elif response.status_code == 408:
            logger.warning(f"{platform_name}: JSON提取超时，尝试 markdown 模式...")
            return _firecrawl_scrape_markdown(url, platform, keyword, city, key, platform_name, timeout)
        elif response.status_code == 402:
            logger.error("Firecrawl 额度不足 (402)，请升级计划或等待额度刷新")
        elif response.status_code == 401:
            logger.error("Firecrawl API Key 无效 (401)，请检查配置")
        elif response.status_code == 429:
            logger.warning("Firecrawl 请求频率超限 (429)，稍后重试")
        else:
            logger.error(f"Firecrawl 请求失败 ({response.status_code})")

    except http_requests.exceptions.Timeout:
        logger.warning(f"{platform_name}: JSON提取超时，尝试 markdown 模式...")
        return _firecrawl_scrape_markdown(url, platform, keyword, city, key, platform_name, timeout)
    except Exception as e:
        logger.error(f"Firecrawl 异常: {e}")

    return []


def _firecrawl_scrape_markdown(url, platform, keyword, city, api_key, platform_name, timeout):
    """Firecrawl markdown 模式 fallback"""
    payload = {
        "url": url,
        "formats": ["markdown"],
        "waitFor": FALLBACK_WAIT_MS,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    try:
        response = http_requests.post(
            f"{FIRECRAWL_API_BASE}/scrape",
            json=payload,
            headers=headers,
            timeout=timeout,
            verify=True
        )
        if response.status_code == 200:
            data = response.json()
            md = data.get("data", {}).get("markdown", "")
            if md:
                raw_jobs = _parse_jobs_from_markdown(md, platform, keyword, city)
                jobs = [_normalize_job(job, platform, city) for job in raw_jobs if _is_valid_job(job)]
                logger.info(f"{platform_name} (markdown): 获取到 {len(jobs)} 个职位")
                return jobs
    except Exception as e:
        logger.error(f"{platform_name} markdown fallback 也失败: {e}")
    return []


def _fetch_markdown_only(url, api_key, platform_name, timeout):
    """仅获取 markdown 内容（用于 URL 补全）"""
    payload = {"url": url, "formats": ["markdown"], "waitFor": FALLBACK_WAIT_MS}
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    try:
        response = http_requests.post(
            f"{FIRECRAWL_API_BASE}/scrape", json=payload, headers=headers, timeout=timeout
        )
        if response.status_code == 200:
            return response.json().get("data", {}).get("markdown", "")
    except Exception as e:
        logger.debug(f"获取markdown失败: {e}")
    return ""


def _fuzzy_match_job(job_a: Dict, job_b: Dict) -> bool:
    """模糊匹配两个职位是否相同（用于 URL 补全）"""
    title_a = job_a.get("title", "").lower()
    title_b = job_b.get("title", "").lower()
    company_a = job_a.get("company", "").lower()
    company_b = job_b.get("company", "").lower()
    if title_a and title_b and title_a == title_b:
        if company_a and company_b and company_a == company_b:
            return True
    if title_a and title_b:
        shorter, longer = (title_a, title_b) if len(title_a) <= len(title_b) else (title_b, title_a)
        if shorter in longer and len(shorter) >= MIN_FUZZY_MATCH_LENGTH:
            return True
    return False


def _is_valid_job(job: Dict) -> bool:
    if not job:
        return False
    title = job.get("job_title", "") or job.get("title", "")
    company = job.get("company_name", "") or job.get("company", "")
    return bool(title or company)


def _validate_job_url(url: str, platform: str) -> str:
    if not url:
        return ""
    if not url.startswith("http"):
        return ""
    fake_indicators = FAKE_URL_INDICATORS
    for indicator in fake_indicators:
        if indicator in url.lower():
            return ""
    if platform == "zhaopin":
        if "zhaopin.com" not in url.lower():
            return ""
    if platform == "liepin":
        if "liepin.com" not in url.lower():
            return ""
    return url


def _normalize_job(raw: Dict, platform: str, city: str) -> Dict:
    title = raw.get("job_title", "") or raw.get("title", "")
    company = raw.get("company_name", "") or raw.get("company", "")
    salary = raw.get("salary", "面议")
    location = raw.get("location", "")
    experience = raw.get("experience", "")
    education = raw.get("education", "")
    description = raw.get("job_description", "") or raw.get("description", "")
    company_size = raw.get("company_size", "")
    company_type = raw.get("company_type", "")
    tags = raw.get("tags", [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    url = raw.get("url", "")
    if url:
        url = _validate_job_url(url, platform)
    publish_date = raw.get("publish_date", "") or raw.get("publishDate", "")

    if not description and url:
        description = f"查看职位详情: {url}"
    job = build_job_dict(
        platform=platform, city=city, title=title, company=company,
        salary=salary, district=location, experience=experience,
        education=education, tags=tags, url=url, description=description,
        publish_date=publish_date, company_size=company_size,
        company_type=company_type,
    )
    return job


def _merge_multiline_links(markdown: str) -> str:
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\s*\n', r'[\1](\2', markdown)


def _parse_jobs_from_markdown(markdown: str, platform: str, keyword: str, city: str) -> List[Dict]:
    jobs = []
    markdown = _merge_multiline_links(markdown)
    lines = markdown.split("\n")
    stripped = [l.strip() for l in lines]

    _SKIP_TITLES = {'首页', '登录', '注册', '推荐', '频道', '招聘', '测评',
                    '社区', '海外', '校园', '高端', '我要招人', '清空', '不限',
                    '智能匹配', '薪酬最高', '最新发布', '500强', '100强',
                    '专精特新', '独角兽', '高新', '制造业', '创新企业', '财富',
                    '国有企业', '立即沟通', '立即投递', '收藏'}

    _SALARY_RE = re.compile(
        r'(\d+[\.\d]*[kK万]?[-~到]\d+[\.\d]*[kK万]?(?:元|薪|/\w+)?(?:·\d+薪)?)')
    _EXP_RE = re.compile(r'(\d+[-~到]\d+年|\d+年以上|\d+年以下|1年以下|经验不限)')
    _EDU_RE = re.compile(r'(本科及以上|硕士及以上|博士及以上|大专及以上|统招本科|本科|硕士|博士|大专|中专|高中|学历不限)')
    _LOCATION_RE = re.compile(r'([\u4e00-\u9fff]+·[\u4e00-\u9fff]+(?:·[\u4e00-\u9fff]+)?)')
    _COMPANY_RE = re.compile(r'\[([^\]]+)\]\(https?://[^)]*companydetail[^)]*\)')
    _LIEPIN_INLINE_RE = re.compile(
        r'([\u4e00-\u9fff\w/（）()\-\s]+?)'
        r'(?:\\\\\\\n|\\\\\n)+'
        r'(?:【([^\】]+)】)?'
        r'(?:\\\\\\\n|\\\\\n)+'
        r'(?:急聘)?'
        r'(\d+[\.\d]*[kK万]?[-~到]\d+[\.\d]*[kK万]?(?:·\d+薪)?|薪资面议)?'
        r'(?:\\\\\\\n|\\\\\n)+'
        r'(?:(\d+[-~到]\d+年|\d+年以上|\d+年以下|1年以下|经验不限))?'
        r'(?:\\\\\\\n|\\\\\n)*'
        r'((?:统招)?(?:本科及以上|硕士及以上|博士及以上|大专及以上|本科|硕士|博士|大专|中专|高中|学历不限))?'
    )

    if platform == "zhaopin":
        _JOB_LINK_RE = re.compile(
            r'\[([^\]]+)\]\((https?://[^\s\)]*zhaopin\.com[^\s\)]*)\)')
    elif platform == "liepin":
        _JOB_LINK_RE = re.compile(
            r'\[([^\]]+)\]\((https?://[^\s\)]*liepin\.com[^\s\)]*)\)')
    else:
        _JOB_LINK_RE = re.compile(r'\[([^\]]+)\]\((https?://[^\s\)]+)\)')

    link_positions = []
    for m in _JOB_LINK_RE.finditer(markdown):
        pos = m.start()
        approx_line = markdown[:pos].count('\n')
        link_positions.append((approx_line, m.group(1).strip(), m.group(2).strip()))

    seen_urls = set()
    for approx_line, raw_title, raw_url in link_positions:
        if raw_url in seen_urls:
            continue
        seen_urls.add(raw_url)

        if any(skip in raw_title for skip in _SKIP_TITLES):
            continue

        job = {"job_title": raw_title, "url": raw_url}

        if platform == "liepin" and '\\\\' in raw_title:
            inline = _LIEPIN_INLINE_RE.search(raw_title)
            if inline:
                job["job_title"] = inline.group(1).strip()
                if inline.group(2):
                    job["location"] = inline.group(2)
                if inline.group(3):
                    job["salary"] = inline.group(3)
                if inline.group(4):
                    job["experience"] = inline.group(4)
                if inline.group(5):
                    job["education"] = inline.group(5)

        scan_start = max(0, approx_line - 2)
        scan_end = min(approx_line + MARKDOWN_SCAN_WINDOW, len(stripped))
        window_lines = stripped[scan_start:scan_end]
        window_clean = "\n".join(
            l for l in window_lines
            if not re.search(r'https?://', l) and not l.startswith('![')
        )

        if not job.get("salary"):
            sm = _SALARY_RE.search(window_clean)
            if sm:
                job["salary"] = sm.group(1)

        if not job.get("location"):
            loc_m = _LOCATION_RE.search(window_clean)
            if loc_m:
                job["location"] = loc_m.group(1)

        if not job.get("experience"):
            exp_m = _EXP_RE.search(window_clean)
            if exp_m:
                job["experience"] = exp_m.group(1)

        if not job.get("education"):
            edu_m = _EDU_RE.search(window_clean)
            if edu_m:
                job["education"] = edu_m.group(1)

        comp_m = _COMPANY_RE.search("\n".join(window_lines))
        if comp_m:
            job["company_name"] = comp_m.group(1)

        if platform == "liepin" and not job.get("company_name"):
            _LIEPIN_COMPANY_RE = re.compile(
                r'^([\u4e00-\u9fff][\u4e00-\u9fff\w（）()\-·]{2,30})$', re.MULTILINE)
            companies = _LIEPIN_COMPANY_RE.findall(window_clean)
            for c in companies:
                if c not in _SKIP_TITLES and not re.search(r'\d+k|\d+万|\d+年|本科|硕士|博士|大专|人以上', c):
                    job["company_name"] = c
                    break

        jobs.append(job)

    return jobs


def firecrawl_search_all(
    keyword: str,
    city: str,
    platforms: Optional[List[str]] = None,
    api_key: Optional[str] = None,
) -> List[Dict]:
    """
    使用 Firecrawl 从多个平台搜索职位

    Args:
        keyword: 搜索关键词
        city: 城市
        platforms: 要搜索的平台列表，None 表示全部
        api_key: Firecrawl API Key

    Returns:
        所有平台合并的职位列表
    """
    if platforms is None:
        platforms = list(PLATFORM_URLS.keys())

    all_jobs = []
    for platform in platforms:
        try:
            jobs = firecrawl_scrape_jobs(platform, keyword, city, api_key)
            all_jobs.extend(jobs)
            time.sleep(random.uniform(2, 4))
        except Exception as e:
            logger.error(f"搜索 {platform} 时出错: {e}")
            continue

    return all_jobs


def firecrawl_get_job_detail(
    job_url: str,
    api_key: Optional[str] = None,
) -> Dict:
    """
    使用 Firecrawl 获取职位详情页

    Args:
        job_url: 职位详情页 URL
        api_key: Firecrawl API Key

    Returns:
        职位详情
    """
    key = api_key or get_api_key()
    if not key:
        return {}

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}"
    }

    payload = {
        "url": job_url,
        "formats": ["markdown"],
        "waitFor": DETAIL_WAIT_MS,
    }

    try:
        response = http_requests.post(
            f"{FIRECRAWL_API_BASE}/scrape",
            json=payload,
            headers=headers,
            timeout=DETAIL_TIMEOUT,
            verify=True
        )
        if response.status_code == 200:
            md = response.json().get("data", {}).get("markdown", "")
            if md:
                return _parse_job_detail_from_markdown(md)
    except Exception as e:
        logger.error(f"获取职位详情失败: {e}")

    return {}


def _parse_job_detail_from_markdown(markdown: str) -> Dict:
    if not markdown or len(markdown) < 100:
        return {}

    if 'Verifying the safety' in markdown or 'Verify you are human' in markdown:
        logger.warning("详情页触发人机验证，无法提取内容")
        return {}

    desc_sections = []
    current_section = ""
    section_keywords = ['岗位职责', '职位描述', '工作内容', '岗位要求',
                        '任职要求', '任职资格', '要求', '资格',
                        '福利待遇', '薪酬福利', '员工福利', '福利']

    lines = markdown.split('\n')
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('![') or stripped.startswith('[http'):
            continue
        if any(kw in stripped for kw in ['首页', '登录', '注册', '收藏', '分享',
                                          '立即沟通', '立即投递', '下载APP', '扫码']):
            continue
        if stripped.startswith('#') or stripped.startswith('|') or stripped.startswith('---'):
            continue
        if len(stripped) < 2:
            continue
        is_header = False
        for kw in section_keywords:
            if kw in stripped and len(stripped) < 20:
                if current_section:
                    desc_sections.append(current_section.strip())
                current_section = stripped + "\n"
                is_header = True
                break
        if not is_header and current_section:
            current_section += stripped + "\n"

    if current_section:
        desc_sections.append(current_section.strip())

    if not desc_sections:
        text_lines = [l.strip() for l in lines if l.strip() and len(l.strip()) > 5
                      and not l.strip().startswith('![')
                      and not l.strip().startswith('[http')
                      and not any(kw in l for kw in ['首页', '登录', '注册'])]
        if text_lines:
            desc_sections.append('\n'.join(text_lines[:30]))

    full_desc = '\n\n'.join(desc_sections)
    return {"job_description": full_desc[:MAX_DESCRIPTION_LENGTH * 3] if full_desc else ""}
