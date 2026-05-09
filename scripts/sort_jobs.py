"""
职位排序模块
支持按距离、薪资、贴合度排序
"""

from typing import List, Dict, Optional
from math import radians, sin, cos, sqrt, atan2


# 中国主要城市坐标缓存
CITY_COORDINATES = {
    "北京": (39.9042, 116.4074),
    "上海": (31.2304, 121.4737),
    "深圳": (22.5431, 114.0579),
    "广州": (23.1291, 113.2644),
    "杭州": (30.2741, 120.1551),
    "成都": (30.5728, 104.0668),
    "武汉": (30.5928, 114.3055),
    "西安": (34.3416, 108.9398),
    "南京": (32.0603, 118.7969),
    "重庆": (29.4316, 106.9123),
    "天津": (39.3434, 117.3616),
    "苏州": (31.2989, 120.5853),
    "长沙": (28.2282, 112.9388),
    "郑州": (34.7466, 113.6253),
    "东莞": (23.0489, 113.7447),
    "青岛": (36.0671, 120.3826),
    "沈阳": (41.8057, 123.4328),
    "大连": (38.9140, 121.6147),
    "厦门": (24.4798, 118.0894),
    "福州": (26.0753, 119.2965),
    "济南": (36.6512, 116.6870),
    "石家庄": (38.0428, 114.5149),
    "昆明": (25.0406, 102.7129),
    "南昌": (28.6820, 115.8579),
    "贵阳": (26.6470, 106.6302),
    "太原": (37.8706, 112.5489),
    "哈尔滨": (45.8038, 126.5350),
    "长春": (43.8171, 125.3235),
    "合肥": (31.8206, 117.2272),
    "南宁": (22.8170, 108.3665),
    "海口": (20.0444, 110.1999),
    "兰州": (36.0611, 103.8343),
    "乌鲁木齐": (43.8256, 87.6168),
    "呼和浩特": (40.8424, 111.7492),
    "香港": (22.3193, 114.1694),
    "澳门": (22.1987, 113.5439),
}


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    使用Haversine公式计算两点间的地球距离（公里）
    
    Args:
        lat1, lon1: 第一个点的纬度和经度
        lat2, lon2: 第二个点的纬度和经度
    
    Returns:
        距离（公里）
    """
    R = 6371  # 地球半径（公里）
    
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    return R * c


def geocode_address(address: str) -> Optional[tuple]:
    """
    根据地址字符串获取坐标
    简化版本，使用已知城市坐标
    
    Args:
        address: 地址字符串
    
    Returns:
        (纬度, 经度) 或 None
    """
    if not address:
        return None
    
    # 精确匹配城市名
    for city, coords in CITY_COORDINATES.items():
        if city in address:
            return coords
    
    # 常见区域匹配
    district_mapping = {
        "朝阳": (39.9042, 116.4074),  # 北京朝阳区
        "海淀": (39.9042, 116.4074),
        "浦东": (31.2304, 121.4737),  # 上海浦东
        "南山": (22.5431, 114.0579),  # 深圳南山
        "天河": (23.1291, 113.2644),  # 广州天河
    }
    
    for district, coords in district_mapping.items():
        if district in address:
            return coords
    
    return None


def parse_address_to_coords(address: str) -> tuple:
    """
    将地址解析为坐标
    返回最近城市坐标或默认值
    
    Args:
        address: 地址字符串
    
    Returns:
        (纬度, 经度)
    """
    coords = geocode_address(address)
    if coords:
        return coords
    
    # 默认返回北京坐标
    return (39.9042, 116.4074)


def sort_jobs(
    jobs: List[Dict], 
    sort_by: str = "relevance",
    user_location: Optional[str] = None
) -> List[Dict]:
    """
    对职位列表排序
    
    Args:
        jobs: 职位列表
        sort_by: 排序方式 - distance/salary/relevance
        user_location: 用户位置（用于距离排序）
    
    Returns:
        排序后的职位列表
    """
    if not jobs:
        return []
    
    jobs = [dict(job) for job in jobs]
    
    # 如果需要按距离排序，先计算距离
    if sort_by == "distance" and user_location:
        user_coords = parse_address_to_coords(user_location)
        for job in jobs:
            job_location = job.get('location', '')
            job_coords = parse_address_to_coords(job_location)
            job['distance'] = calculate_distance(
                user_coords[0], user_coords[1],
                job_coords[0], job_coords[1]
            )
    
    # 执行排序
    if sort_by == "distance":
        return sorted(jobs, key=lambda x: x.get('distance', float('inf')))
    elif sort_by == "salary":
        return sorted(jobs, key=lambda x: x.get('salaryNum', 0), reverse=True)
    elif sort_by == "relevance":
        return sorted(jobs, key=lambda x: x.get('relevanceScore', 0), reverse=True)
    else:
        # 默认按贴合度排序
        return sorted(jobs, key=lambda x: x.get('relevanceScore', 0), reverse=True)


def filter_jobs(
    jobs: List[Dict],
    min_salary: Optional[int] = None,
    max_salary: Optional[int] = None,
    experience: Optional[str] = None,
    education: Optional[str] = None,
    exclude_keywords: Optional[List[str]] = None
) -> List[Dict]:
    """
    过滤职位列表
    
    Args:
        jobs: 职位列表
        min_salary: 最低薪资（月薪）
        max_salary: 最高薪资（月薪）
        experience: 工作经验要求
        education: 学历要求
        exclude_keywords: 排除的关键词
    
    Returns:
        过滤后的职位列表
    """
    result = jobs
    
    if min_salary is not None:
        result = [j for j in result if j.get('salaryNum', 0) >= min_salary]
    
    if max_salary is not None:
        result = [j for j in result if j.get('salaryNum', 0) <= max_salary]
    
    if experience:
        result = [j for j in result if experience in j.get('experience', '')]
    
    if education:
        result = [j for j in result if education in j.get('education', '')]
    
    if exclude_keywords:
        for kw in exclude_keywords:
            result = [j for j in result if kw not in j.get('title', '').lower()]
    
    return result


def dedup_jobs(jobs: List[Dict], key: str = "url") -> List[Dict]:
    """
    去重职位列表
    
    Args:
        jobs: 职位列表
        key: 用于去重的键 - url/title+company
    
    Returns:
        去重后的职位列表
    """
    seen = set()
    result = []
    
    for job in jobs:
        if key == "url":
            identifier = job.get('url', '')
        else:
            identifier = f"{job.get('title', '')}_{job.get('company', '')}"
        
        if identifier and identifier not in seen:
            seen.add(identifier)
            result.append(job)
        elif not identifier:
            # 如果没有唯一标识符，保留
            result.append(job)
    
    return result


if __name__ == "__main__":
    # 测试排序
    test_jobs = [
        {"title": "Java开发", "salaryNum": 20000, "distance": 5.0, "relevanceScore": 0.8},
        {"title": "Python工程师", "salaryNum": 25000, "distance": 10.0, "relevanceScore": 0.6},
        {"title": "前端开发", "salaryNum": 18000, "distance": 3.0, "relevanceScore": 0.9},
    ]
    
    print("按薪资排序:", sort_jobs(test_jobs, "salary"))
    print("按距离排序:", sort_jobs(test_jobs, "distance", user_location="北京"))
    print("按贴合度排序:", sort_jobs(test_jobs, "relevance"))