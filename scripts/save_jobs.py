"""
职位保存模块
支持保存为CSV和JSON格式
"""

import csv
import json
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
from common import get_data_dir


DEFAULT_SAVE_DIR = get_data_dir("saved")

ALLOWED_BASE_DIRS = [Path.home() / ".job-hunter"]


def _validate_filepath(filepath) -> Path:
    path = Path(filepath).resolve()
    if not any(str(path).startswith(str(d.resolve())) for d in ALLOWED_BASE_DIRS):
        raise ValueError(f"路径不在允许的目录范围内: {filepath}")
    return path


def generate_filename(keyword: str, city: str, extension: str = "csv") -> str:
    """
    生成文件名
    
    Args:
        keyword: 搜索关键词
        city: 城市名
        extension: 文件扩展名
    
    Returns:
        文件名
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # 清理关键词中的特殊字符
    keyword_clean = "".join(c for c in keyword if c.isalnum() or c in (' ', '-', '_'))
    keyword_clean = keyword_clean.replace(' ', '_')[:20]
    city_clean = city.replace(' ', '_')[:10]
    
    return f"{keyword_clean}_{city_clean}_{timestamp}.{extension}"


def save_to_csv(jobs: List[Dict], filepath: Optional[str] = None, keyword: str = "", city: str = "") -> str:
    """
    保存职位列表为CSV文件
    
    Args:
        jobs: 职位列表
        filepath: 自定义文件路径（可选）
        keyword: 搜索关键词（用于生成文件名）
        city: 城市名（用于生成文件名）
    
    Returns:
        保存的文件路径
    """
    if not jobs:
        raise ValueError("职位列表为空")
    
    # 生成文件名
    if not filepath:
        filename = generate_filename(keyword, city, "csv")
        filepath = DEFAULT_SAVE_DIR / filename
    
    # 确保目录存在
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    
    # 定义CSV列
    columns = [
        "序号",
        "平台",
        "职位名称",
        "公司名称",
        "薪资范围",
        "城市",
        "区域",
        "详细地址",
        "距离(km)",
        "经验要求",
        "学历要求",
        "标签",
        "发布日期",
        "贴合度",
        "职位链接",
        "岗位职责"
    ]
    
    # 准备数据
    rows = []
    for i, job in enumerate(jobs, 1):
        row = {
            "序号": i,
            "平台": job.get('sourceName', ''),
            "职位名称": job.get('title', ''),
            "公司名称": job.get('company', ''),
            "薪资范围": job.get('salary', ''),
            "城市": job.get('city', ''),
            "区域": job.get('district', ''),
            "详细地址": job.get('location', ''),
            "距离(km)": job.get('distance', 0),
            "经验要求": job.get('experience', ''),
            "学历要求": job.get('education', ''),
            "标签": '|'.join(job.get('tags', [])),
            "发布日期": job.get('publishDate', ''),
            "贴合度": f"{job.get('relevanceScore', 0):.2%}",
            "职位链接": job.get('url', ''),
            "岗位职责": job.get('description', '')
        }
        rows.append(row)
    
    # 写入CSV
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    
    return str(filepath)


def save_to_json(jobs: List[Dict], filepath: Optional[str] = None, keyword: str = "", city: str = "") -> str:
    """
    保存职位列表为JSON文件
    
    Args:
        jobs: 职位列表
        filepath: 自定义文件路径（可选）
        keyword: 搜索关键词（用于生成文件名）
        city: 城市名（用于生成文件名）
    
    Returns:
        保存的文件路径
    """
    if not jobs:
        raise ValueError("职位列表为空")
    
    # 生成文件名
    if not filepath:
        filename = generate_filename(keyword, city, "json")
        filepath = DEFAULT_SAVE_DIR / filename
    
    # 确保目录存在
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    
    # 准备输出数据
    output = {
        "meta": {
            "keyword": keyword,
            "city": city,
            "count": len(jobs),
            "saved_at": datetime.now().isoformat(),
            "version": "1.0"
        },
        "jobs": jobs
    }
    
    # 写入JSON
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    return str(filepath)


def save_with_format(
    jobs: List[Dict],
    format: str = "csv",
    filepath: Optional[str] = None,
    keyword: str = "",
    city: str = ""
) -> str:
    """
    根据格式保存职位列表
    
    Args:
        jobs: 职位列表
        format: 保存格式 - csv/json/excel
        filepath: 自定义文件路径（可选）
        keyword: 搜索关键词（用于生成文件名）
        city: 城市名（用于生成文件名）
    
    Returns:
        保存的文件路径
    """
    format = format.lower()
    
    if format == "csv":
        return save_to_csv(jobs, filepath, keyword, city)
    elif format == "json":
        return save_to_json(jobs, filepath, keyword, city)
    elif format == "excel":
        return save_to_excel(jobs, filepath, keyword, city)
    else:
        raise ValueError(f"不支持的格式: {format}")


def save_to_excel(jobs: List[Dict], filepath: Optional[str] = None, keyword: str = "", city: str = "") -> str:
    if not jobs:
        raise ValueError("职位列表为空")
    if not filepath:
        filename = generate_filename(keyword, city, "xlsx")
        filepath = DEFAULT_SAVE_DIR / filename
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "职位列表"
        headers = ["序号", "平台", "职位名称", "公司名称", "薪资范围", "城市", "区域",
                   "距离(km)", "经验要求", "学历要求", "标签", "发布日期", "贴合度", "职位链接"]
        ws.append(headers)
        for i, job in enumerate(jobs, 1):
            ws.append([
                i, job.get('sourceName', ''), job.get('title', ''), job.get('company', ''),
                job.get('salary', ''), job.get('city', ''), job.get('district', ''),
                job.get('distance', 0), job.get('experience', ''), job.get('education', ''),
                '|'.join(job.get('tags', [])), job.get('publishDate', ''),
                job.get('relevanceScore', 0), job.get('url', '')
            ])
        wb.save(filepath)
    except ImportError:
        fallback = str(filepath).replace('.xlsx', '.csv')
        save_to_csv(jobs, fallback, keyword, city)
        filepath = fallback
    return str(filepath)


def load_saved_jobs(filepath: str) -> List[Dict]:
    """
    从文件加载保存的职位
    
    Args:
        filepath: 文件路径
    
    Returns:
        职位列表
    """
    filepath = _validate_filepath(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"文件不存在: {filepath}")
    
    if filepath.suffix == '.json':
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("JSON文件格式错误: 期望顶层为对象")
        jobs = data.get('jobs', [])
        if not isinstance(jobs, list):
            raise ValueError("JSON文件格式错误: 'jobs' 应为数组")
        return jobs
    if filepath.suffix == '.csv':
        with open(filepath, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            return list(reader)
    else:
        raise ValueError(f"不支持的文件格式: {filepath.suffix}")


def list_saved_files() -> List[Dict]:
    """
    列出所有已保存的文件
    
    Returns:
        文件信息列表
    """
    if not DEFAULT_SAVE_DIR.exists():
        return []
    
    files = []
    for f in DEFAULT_SAVE_DIR.iterdir():
        if f.is_file():
            stat = f.stat()
            files.append({
                "name": f.name,
                "path": str(f),
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
    
    # 按修改时间倒序
    files.sort(key=lambda x: x['modified'], reverse=True)
    return files


if __name__ == "__main__":
    # 测试保存
    test_jobs = [
        {
            "source": "51job",
            "sourceName": "前程无忧",
            "title": "通信工程师",
            "company": "华为技术有限公司",
            "salary": "20000-35000",
            "salaryNum": 27500,
            "city": "北京",
            "district": "海淀区",
            "location": "北京市海淀区中关村",
            "distance": 5.2,
            "experience": "3-5年",
            "education": "本科",
            "tags": ["五险一金", "年终奖", "弹性工作"],
            "publishDate": "2026-05-01",
            "relevanceScore": 0.92,
            "url": "https://example.com/job/1",
            "description": "岗位职责：..."
        }
    ]
    
    # 保存测试
    csv_path = save_to_csv(test_jobs, keyword="通信工程师", city="北京")
    print(f"CSV保存至: {csv_path}")
    
    json_path = save_to_json(test_jobs, keyword="通信工程师", city="北京")
    print(f"JSON保存至: {json_path}")
    
    print("\n已保存文件列表:")
    for f in list_saved_files():
        print(f"  {f['name']} - {f['size']} bytes - {f['modified']}")