"""
职位搜索模块
从各招聘平台搜索职位信息
优先使用 Firecrawl API，失败回退到直接API请求
"""

import requests
import time
import random
import re
import logging
from typing import List, Dict, Optional
from common import (
    MAX_DESCRIPTION_LENGTH, PLATFORMS, API_PAGE_SIZE, API_TIMEOUT,
    extract_salary_number, build_job_dict,
)

logger = logging.getLogger("job-hunter")


def _get_firecrawl_module():
    try:
        import importlib, sys, os
        _scripts_dir = os.path.dirname(os.path.abspath(__file__))
        if _scripts_dir not in sys.path:
            sys.path.insert(0, _scripts_dir)
        return importlib.import_module("firecrawl_search")
    except ImportError:
        return None


def search_all_platforms(
    keyword: str,
    city: str,
    user_location: Optional[str] = None,
    salary_range: Optional[tuple] = None,
    experience: Optional[str] = None,
    education: Optional[str] = None,
    sort_by: str = "relevance",
    limit: int = 10,
    use_firecrawl: bool = True
) -> Dict:
    from sort_jobs import sort_jobs

    all_jobs = []
    search_method = "direct_api"

    successful_platforms = set()
    if use_firecrawl:
        _fc_mod = _get_firecrawl_module()
        if _fc_mod and _fc_mod.is_configured():
            logger.info("使用 Firecrawl API 搜索职位(并发)...")
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(PLATFORMS)) as executor:
                future_to_platform = {
                    executor.submit(_fc_mod.firecrawl_scrape_jobs, p, keyword, city): p 
                    for p in PLATFORMS
                }
                for future in concurrent.futures.as_completed(future_to_platform):
                    platform_key = future_to_platform[future]
                    try:
                        fc_jobs = future.result()
                        if fc_jobs:
                            all_jobs.extend(fc_jobs)
                            successful_platforms.add(platform_key)
                            logger.info(f"Firecrawl {platform_key} 获取到 {len(fc_jobs)} 个职位")
                        else:
                            logger.warning(f"Firecrawl {platform_key} 未获取到数据，将回退到直接API")
                    except Exception as e:
                        logger.error(f"Firecrawl {platform_key} 搜索出错: {e}")
            if successful_platforms:
                search_method = "firecrawl"

    # Per-platform fallback
    for platform_key in PLATFORMS:
        if platform_key not in successful_platforms:
            logger.info(f"使用直接API搜索 {platform_key}...")
            try:
                jobs = search_platform(platform_key, keyword, city)
                if jobs:
                    all_jobs.extend(jobs)
                    logger.info(f"直接API {platform_key} 获取到 {len(jobs)} 个职位")
                time.sleep(random.uniform(0.5, 1.5))
            except Exception as e:
                logger.error(f"搜索 {PLATFORMS[platform_key]['name']} 时出错: {e}")

    all_jobs = dedup_jobs_list(all_jobs)

    if not all_jobs:
        logger.warning("所有平台均未获取到数据")
        search_method = "no_data"

    for job in all_jobs:
        job['relevanceScore'] = calculate_relevance(job, keyword)

    all_jobs = sort_jobs(all_jobs, sort_by, user_location)
    result_jobs = all_jobs[:limit]

    _enrich_job_details(result_jobs, use_firecrawl, max_detail=len(result_jobs))

    return {
        "code": 200,
        "message": "success",
        "data": {
            "total": len(all_jobs),
            "list": result_jobs,
            "search_method": search_method,
            "filters_applied": {
                "salary_range": salary_range,
                "experience": experience,
                "education": education
            },
            "summary": generate_summary(all_jobs)
        }
    }


def _local_scrape_liepin_detail(url: str) -> str:
    try:
        import requests
        from bs4 import BeautifulSoup
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
        }
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, 'html.parser')
            intro = soup.find('dd', {'data-selector': 'job-intro-content'}) or soup.find('div', class_='job-intro')
            if intro:
                return intro.get_text(separator='\n').strip()
    except Exception as e:
        logger.debug(f"Local scrape failed for Liepin {url}: {e}")
    return ""


def _enrich_job_details(jobs: List[Dict], use_firecrawl: bool = True, max_detail: int = 10):
    if not use_firecrawl:
        return
    _fc_mod = _get_firecrawl_module()
    if not _fc_mod or not _fc_mod.is_configured():
        return

    jobs_to_enrich = []
    for job in jobs:
        url = job.get('url', '')
        has_desc = job.get('description', '') and not job['description'].startswith('查看职位详情')
        # Skip Zhaopin since detail page is blocked by Security Verification WAF
        if url and not has_desc and "zhaopin.com" not in url:
            jobs_to_enrich.append(job)
        if len(jobs_to_enrich) >= max_detail:
            break

    if not jobs_to_enrich:
        return

    import concurrent.futures
    enriched = 0
    logger.info(f"并发获取 {len(jobs_to_enrich)} 个职位详情...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_job = {}
        for job in jobs_to_enrich:
            url = job['url']
            if "liepin.com" in url:
                future_to_job[executor.submit(_local_scrape_liepin_detail, url)] = job
            else:
                future_to_job[executor.submit(_fc_mod.firecrawl_get_job_detail, url)] = job

        for future in concurrent.futures.as_completed(future_to_job):
            job = future_to_job[future]
            try:
                result = future.result()
                desc = ""
                if isinstance(result, str):
                    desc = result
                elif isinstance(result, dict):
                    desc = result.get('job_description', '')
                if desc:
                    job['description'] = desc[:MAX_DESCRIPTION_LENGTH * 3]
                    enriched += 1
            except Exception as e:
                logger.error(f"获取详情失败 ({job.get('title', '')[:10]}): {e}")

    if enriched:
        logger.info(f"成功补充 {enriched} 个职位详情")


def search_platform(
    platform: str,
    keyword: str,
    city: str,
    salary_range: Optional[tuple] = None,
    experience: Optional[str] = None,
    education: Optional[str] = None
) -> List[Dict]:
    config = PLATFORMS.get(platform)
    if not config:
        return []
    try:
        url = config["api_url"]
        headers = config["headers"]
        params = {"keyword": keyword, "city": city, "pageSize": API_PAGE_SIZE}
        response = requests.get(url, params=params, headers=headers, timeout=API_TIMEOUT, verify=True)
        if response.status_code == 200:
            return _parse_api_response(platform, keyword, city, response.json())
    except Exception as e:
        logger.error(f"{config['name']} API请求失败: {e}")
    return []


def _parse_api_response(platform: str, keyword: str, city: str, data: Dict) -> List[Dict]:
    jobs = []
    items = []
    if platform == "zhaopin":
        items = data.get("data", {}).get("results", [])
        for item in items:
            job = _make_job(platform, keyword, city,
                title=item.get("jobName", ""),
                company=item.get("company", {}).get("name", ""),
                salary=item.get("salary", "面议"),
                district=item.get("businessArea", ""),
                experience=item.get("workingExp", {}).get("name", ""),
                education=item.get("eduLevel", {}).get("name", ""),
                tags=item.get("welfare", []),
                url=item.get("positionUrl", ""))
            jobs.append(job)
    elif platform == "liepin":
        items = data.get("data", {}).get("jobList", [])
        for item in items:
            job = _make_job(platform, keyword, city,
                title=item.get("jobTitle", ""),
                company=item.get("companyName", ""),
                salary=item.get("salary", "面议"),
                district=item.get("district", ""),
                experience=item.get("requireWorkYears", ""),
                education=item.get("requireEduLevel", ""),
                tags=item.get("tags", []),
                url=f"https://www.liepin.com/job/{item.get('jobId', '')}.shtml",
                description=item.get("jobDesc", ""))
            jobs.append(job)
    return jobs


def _make_job(platform, keyword, city, title="", company="", salary="面议",
              district="", experience="", education="", tags=None,
              url="", description="", publishDate="") -> Dict:
    job = build_job_dict(
        platform=platform, city=city, title=title, company=company,
        salary=salary, district=district, experience=experience,
        education=education, tags=tags, url=url, description=description,
        publish_date=publishDate,
    )
    return job


def dedup_jobs_list(jobs: List[Dict]) -> List[Dict]:
    seen = set()
    unique = []
    for job in jobs:
        job_id = f"{job.get('source', '')}_{job.get('title', '')}_{job.get('company', '')}"
        if job_id not in seen:
            seen.add(job_id)
            unique.append(job)
    return unique




def calculate_relevance(job: Dict, keyword: str) -> float:
    if not keyword:
        return 0.5
    keyword = keyword.lower()
    title = job.get('title', '').lower()
    desc = job.get('description', '').lower()
    tags = ' '.join(str(t) for t in job.get('tags', [])).lower()
    score = 0.0
    for kw in keyword.split():
        if kw in title: score += 0.4
        if kw in desc: score += 0.3
        if kw in tags: score += 0.2
    if keyword in title: score += 0.2
    return min(score, 1.0)


def generate_summary(jobs: List[Dict]) -> Dict:
    if not jobs:
        return {}
    salaries = [j['salaryNum'] for j in jobs if j.get('salaryNum', 0) > 0]
    companies = list(set(j.get('company', '')[:8] for j in jobs if j.get('company')))[:5]
    districts = list(set(j.get('district', '') for j in jobs if j.get('district')))[:5]
    return {
        "avgSalary": sum(salaries) // len(salaries) if salaries else 0,
        "maxSalary": max(salaries) if salaries else 0,
        "minSalary": min(salaries) if salaries else 0,
        "topCompanies": companies,
        "topLocations": districts,
    }


def search_specific_platform(
    platform: str, keyword: str, city: str,
    salary_range: Optional[tuple] = None,
    experience: Optional[str] = None,
    education: Optional[str] = None,
    limit: int = 20,
    use_firecrawl: bool = True
) -> Dict:
    if platform not in PLATFORMS:
        return {"code": 400, "message": f"不支持的平台: {platform}"}

    jobs = []
    if use_firecrawl:
        _fc_mod = _get_firecrawl_module()
        if _fc_mod and _fc_mod.is_configured():
            logger.info(f"使用 Firecrawl 搜索 {PLATFORMS[platform]['name']}...")
            jobs = _fc_mod.firecrawl_scrape_jobs(platform, keyword, city)
            if jobs:
                logger.info(f"Firecrawl 获取 {len(jobs)} 个职位")
            else:
                logger.warning("Firecrawl 未获取到数据，回退到直接API")

    if not jobs:
        jobs = search_platform(platform, keyword, city, salary_range, experience, education)

    for job in jobs:
        job['relevanceScore'] = calculate_relevance(job, keyword)
    return {
        "code": 200, "message": "success",
        "data": {
            "platform": platform,
            "platformName": PLATFORMS[platform]["name"],
            "keyword": keyword, "city": city,
            "total": len(jobs), "list": jobs[:limit],
        }
    }
