"""
职位卡片格式化模块
将职位列表格式化为美观的卡片式输出（包含详情和链接）
"""

from typing import List, Dict, Optional
from common import SOURCE_EMOJI, SOURCE_NAME_MAP


def format_job_card(job: Dict, index: int = 1, include_description: bool = True) -> str:
    """
    格式化单个职位为卡片样式（完整版）
    
    Args:
        job: 职位信息字典
        index: 序号
        include_description: 是否包含详细描述
    
    Returns:
        格式化的卡片字符串
    """
    emoji = SOURCE_EMOJI.get(job.get('source', ''), "📌")
    source_display = SOURCE_NAME_MAP.get(job.get('source', ''), job.get('source', '未知'))
    
    # 薪资显示
    salary = job.get('salary', '面议')
    
    # 距离显示
    distance = job.get('distance', 0)
    distance_str = f"{distance:.1f}km" if distance else "未知"
    
    # 贴合度显示
    relevance = job.get('relevanceScore', 0)
    relevance_bar = get_relevance_bar(relevance)
    
    # 标签处理
    tags = job.get('tags', [])
    tags_str = " | ".join(tags) if tags else "暂无"
    
    # URL处理
    url = job.get('url', '')
    url_display = url if url else "暂无链接"
    
    # 公司规模
    company_size = job.get('companySize', '')
    company_type = job.get('companyType', '')
    company_info = ""
    if company_size or company_type:
        parts = [p for p in [company_size, company_type] if p]
        company_info = " | ".join(parts)
    
    # 构造卡片
    card_lines = [
        f"{'═' * 55}",
        f"{emoji} 【{index}】{job.get('title', '未知')}",
        f"{'═' * 55}",
        "",
        f"🏢 公司：{job.get('company', '未知')}",
        f"💰 薪资：{salary}",
        f"📍 地点：{job.get('district', job.get('city', '未知'))} {job.get('location', '')}",
        f"🗺️ 距离：{distance_str}",
        f"📚 经验：{job.get('experience', '不限')} | 🎓 学历：{job.get('education', '不限')}",
    ]
    
    # 公司信息
    if company_info:
        card_lines.append(f"🏭 性质：{company_info}")
    
    # 福利标签
    card_lines.append(f"🏷️ 福利：{tags_str}")
    
    # 贴合度
    card_lines.append(f"📊 贴合度：{relevance_bar} ({relevance:.0%})")
    
    # 发布信息
    card_lines.append(f"📅 发布：{job.get('publishDate', '未知')}")
    
    # 详细描述
    if include_description and job.get('description'):
        card_lines.append("")
        card_lines.append(f"{'─' * 55}")
        card_lines.append(f"📋 岗位职责：")
        desc = job.get('description', '')
        # 格式化描述文本
        if len(desc) > 300:
            desc = desc[:300] + "..."
        card_lines.append(f"{desc}")
    
    # 职位链接
    card_lines.append("")
    card_lines.append(f"{'─' * 55}")
    card_lines.append(f"🔗 投递链接：")
    if url:
        card_lines.append(f"   {url}")
        card_lines.append(f"   【{source_display}】直达投递")
    else:
        card_lines.append(f"   暂无链接，请在招聘平台搜索")
    
    card_lines.append(f"{'═' * 55}")
    
    return "\n".join(card_lines)


def format_job_card_compact(job: Dict, index: int = 1) -> str:
    """
    格式化单个职位为紧凑样式（简洁版）
    
    Args:
        job: 职位信息字典
        index: 序号
    
    Returns:
        格式化的紧凑卡片字符串
    """
    emoji = SOURCE_EMOJI.get(job.get('source', ''), "📌")
    
    # 贴合度条
    relevance = job.get('relevanceScore', 0)
    bar = get_relevance_bar(relevance, 6)
    
    # URL（缩短显示）
    url = job.get('url', '')
    url_short = url[:60] + "..." if len(url) > 60 else url
    
    lines = [
        f"",
        f"{emoji} #{index} {job.get('title', '未知')} @ {job.get('company', '未知')}",
        f"   💰 {job.get('salary', '面议')} | 📍 {job.get('district', '')} | ⏱️ {job.get('experience', '-')}",
        f"   📊 {bar} {relevance:.0%} | 🏷️ {', '.join(job.get('tags', [])[:2]) or '暂无'}",
        f"   🔗 {url_short or '暂无链接'}",
        f"   📋 来源：{job.get('sourceName', job.get('source', ''))} | {job.get('publishDate', '')}",
        f""
    ]
    
    return "\n".join(lines)


def get_relevance_bar(score: float, length: int = 10) -> str:
    """
    生成贴合度进度条
    
    Args:
        score: 贴合度分数 (0-1)
        length: 进度条长度
    
    Returns:
        进度条字符串
    """
    filled = int(score * length)
    empty = length - filled
    return "█" * filled + "░" * empty


def format_job_list_cards(jobs: List[Dict], title: str = "职位列表", include_description: bool = True) -> str:
    """
    格式化职位列表为卡片式输出（完整版）
    
    Args:
        jobs: 职位列表
        title: 列表标题
        include_description: 是否包含详细描述
    
    Returns:
        格式化的卡片列表字符串
    """
    if not jobs:
        return "😔 暂时没有找到符合条件的职位"
    
    lines = [f"\n🎯 **{title}** ({len(jobs)}个结果)\n"]
    
    for i, job in enumerate(jobs, 1):
        lines.append(format_job_card(job, i, include_description))
    
    return "\n".join(lines)


def format_summary(summary: Dict, keyword: str, city: str) -> str:
    """
    格式化统计摘要
    
    Args:
        summary: 摘要信息
        keyword: 搜索关键词
        city: 城市
    
    Returns:
        格式化的摘要字符串
    """
    avg_salary = summary.get('avgSalary', 0)
    max_salary = summary.get('maxSalary', 0)
    min_salary = summary.get('minSalary', 0)
    top_companies = summary.get('topCompanies', [])
    top_locations = summary.get('topLocations', [])
    
    salary_str = f"{avg_salary//1000}K" if avg_salary else "暂无数据"
    max_salary_str = f"{max_salary//1000}K" if max_salary else "暂无"
    min_salary_str = f"{min_salary//1000}K" if min_salary else "暂无"
    companies_str = "、".join(top_companies[:5]) if top_companies else "暂无数据"
    locations_str = "、".join(top_locations[:5]) if top_locations else "暂无数据"
    
    return f"""
╔{'═'*50}╗
║ 📈 搜索统计                                         ║
╠{'═'*50}╣
║ 🔍 关键词：{keyword:<35}║
║ 📍 城市：{city:<38}║
╠{'═'*50}╣
║ 💰 薪资范围：{min_salary_str} - {max_salary_str:<6} | 平均：{salary_str:<8}║
║ 🏢 热门公司：{companies_str[:28]:<30}║
║ 📊 热门区域：{locations_str[:28]:<30}║
╚{'═'*50}╝"""


def format_search_result(result: Dict, keyword: str, city: str, sort_by: str = "relevance") -> str:
    """
    格式化完整搜索结果（包含详情和链接）
    
    Args:
        result: 搜索结果字典
        keyword: 搜索关键词
        city: 城市
        sort_by: 排序方式
    
    Returns:
        格式化的完整结果字符串
    """
    sort_labels = {
        "distance": "距离优先",
        "salary": "薪资优先",
        "relevance": "贴合度优先"
    }
    
    sort_label = sort_labels.get(sort_by, "贴合度优先")
    
    data = result.get('data', {})
    jobs = data.get('list', [])
    summary = data.get('summary', {})
    total = data.get('total', 0)
    
    lines = [
        f"\n{'═'*60}",
        f"  🔍 职位搜索结果",
        f"{'═'*60}",
        f"📌 关键词：{keyword} | 📍 城市：{city}",
        f"📊 排序：{sort_label} | 总计：{total}个职位",
        f"{'─'*60}"
    ]
    
    # 添加统计摘要
    if summary:
        lines.append(format_summary(summary, keyword, city))
    
    lines.append("")
    lines.append(f"{'═'*60}")
    lines.append("  🎯 搜索结果")
    lines.append(f"{'═'*60}")
    
    # 添加职位列表（完整卡片）
    for i, job in enumerate(jobs, 1):
        lines.append(format_job_card(job, i, include_description=True))
    
    # 添加操作提示
    lines.append("")
    lines.append(f"{'─'*60}")
    lines.append("💡 操作提示")
    lines.append(f"{'─'*60}")
    lines.append("• 回复「收藏 #序号」收藏该职位")
    lines.append("• 回复「匹配 #序号」分析简历匹配度")
    lines.append("• 回复「谈判 #序号」获取薪资谈判建议")
    lines.append("• 回复「保存」保存所有结果到文件")
    
    return "\n".join(lines)


def format_table_output(jobs: List[Dict], show_url: bool = True) -> str:
    """
    格式化为紧凑表格（适合控制台）
    
    Args:
        jobs: 职位列表
        show_url: 是否显示URL
    
    Returns:
        表格字符串
    """
    if not jobs:
        return "暂无数据"
    
    # 表头
    header = f"{'序号':>4} | {'职位':<12} | {'公司':<10} | {'薪资':<10} | {'地区':<6} | {'平台':<4}"
    separator = "-" * len(header)
    
    lines = [header, separator]
    
    for i, job in enumerate(jobs[:20], 1):
        title = job.get('title', '未知')[:11]
        company = job.get('company', '未知')[:9]
        salary = job.get('salary', '面议')[:9]
        district = job.get('district', '')[:5]
        source = job.get('source', '')[:3]
        
        line = f"{i:>4} | {title:<12} | {company:<10} | {salary:<10} | {district:<6} | {source:<4}"
        lines.append(line)
    
    # 如果显示URL，单独列出
    if show_url:
        lines.append("")
        lines.append("🔗 职位链接：")
        for i, job in enumerate(jobs[:10], 1):
            url = job.get('url', '暂无')
            source_name = job.get('sourceName', job.get('source', ''))
            lines.append(f"  {i}. [{source_name}] {url or '暂无'}")
    
    return "\n".join(lines)


def format_job_list_with_urls(jobs: List[Dict], keyword: str = "", city: str = "") -> str:
    """
    格式化职位列表（强调链接版本）
    
    Args:
        jobs: 职位列表
        keyword: 搜索关键词
        city: 城市
    
    Returns:
        格式化的字符串
    """
    if not jobs:
        return "😔 暂无符合条件的职位"
    
    lines = [
        f"\n{'━'*60}",
        f"  📋 职位列表 - {keyword} @ {city}",
        f"{'━'*60}\n"
    ]
    
    for i, job in enumerate(jobs, 1):
        title = job.get('title', '未知')
        company = job.get('company', '未知')
        salary = job.get('salary', '面议')
        district = job.get('district', '')
        experience = job.get('experience', '-')
        education = job.get('education', '-')
        url = job.get('url', '')
        source = job.get('sourceName', job.get('source', ''))
        
        lines.extend([
            f"【{i}】{title}",
            f"   公司：{company}",
            f"   薪资：{salary} | 地区：{district}",
            f"   要求：{experience} | {education}",
            f"   来源：{source}",
        ])
        
        # 职位描述
        desc = job.get('description', '')
        if desc:
            if len(desc) > 200:
                desc = desc[:200] + "..."
            lines.append(f"   职责：{desc}")
        
        # 链接（重点显示）
        if url:
            lines.append(f"   🔗 投递：{url}")
        else:
            lines.append(f"   🔗 投递：请在 {source} 搜索「{title}」")
        
        lines.append("")
    
    return "\n".join(lines)


if __name__ == "__main__":
    # 测试
    test_jobs = [
        {
            "source": "51job",
            "sourceName": "前程无忧",
            "title": "高级通信工程师",
            "company": "华为技术有限公司",
            "salary": "25000-40000",
            "salaryNum": 32500,
            "city": "北京",
            "district": "海淀区",
            "location": "北京市海淀区中关村软件园",
            "distance": 5.2,
            "experience": "3-5年",
            "education": "本科",
            "tags": ["五险一金", "年终奖", "弹性工作", "股票期权"],
            "publishDate": "2026-05-01",
            "relevanceScore": 0.95,
            "url": "https://jobs.51job.com/beijing/123456789.html",
            "description": """岗位职责：
1. 负责5G通信系统的架构设计与优化
2. 主导无线通信协议栈开发，解决关键技术难题
3. 参与团队技术方案评审，提供专业指导意见
4. 跟踪行业最新技术趋势，推动技术革新

任职要求：
1. 通信工程、电子信息相关专业本科及以上学历
2. 3年以上通信行业工作经验
3. 熟悉LTE/5G通信协议，有实际项目经验
4. 具备良好的沟通能力和团队协作精神""",
            "companySize": "10000人以上",
            "companyType": "上市公司"
        },
        {
            "source": "liepin",
            "sourceName": "猎聘",
            "title": "5G通信工程师",
            "company": "中兴通讯股份有限公司",
            "salary": "20k-35k",
            "city": "北京",
            "district": "朝阳区",
            "location": "北京市朝阳区望京SOHO",
            "distance": 8.5,
            "experience": "1-3年",
            "education": "本科",
            "tags": ["六险一金", "免费三餐", "下午茶"],
            "publishDate": "2026-05-02",
            "relevanceScore": 0.92,
            "url": "https://www.liepin.com/job/12345.shtml",
            "description": """岗位职责：
1. 负责5G基站软件开发与维护
2. 参与无线通信模块的设计与实现
3. 编写技术文档和测试用例

任职要求：
1. 通信、计算机相关专业
2. 熟悉C/C++编程，了解嵌入式开发
3. 有通信行业实习或项目经验优先""",
        }
    ]
    
    print("=== 完整卡片格式 ===")
    for i, job in enumerate(test_jobs, 1):
        print(format_job_card(job, i, include_description=True))
    
    print("\n\n=== 简洁表格格式（含链接）===")
    print(format_job_list_with_urls(test_jobs, "通信工程师", "北京"))