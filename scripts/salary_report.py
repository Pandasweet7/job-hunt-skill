"""
行业薪资报告模块
生成各行业/职位/城市的薪资分析报告
"""

import json
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict


# 行业薪资基准数据（基于市场调研的模拟数据）
# 实际使用时应该从真实数据源获取
INDUSTRY_SALARY_DATA = {
    "互联网": {
        "description": "中国最热门行业，薪资水平最高",
        "base_salary": 25000,
        "growth_rate": 0.15,
        "premium_skills": ["AI/ML", "云原生", "大数据", "安全"],
        "sub_industries": {
            "电商": {"multiplier": 1.0, "description": "淘宝/京东/拼多多等"},
            "社交": {"multiplier": 1.05, "description": "微信/微博/抖音等"},
            "游戏": {"multiplier": 1.10, "description": "腾讯/网易/米哈游等"},
            "金融科技": {"multiplier": 1.15, "description": "蚂蚁/京东金融/陆金所等"},
            "企业服务": {"multiplier": 0.95, "description": "钉钉/飞书/企业微信等"},
            "在线教育": {"multiplier": 0.90, "description": "作业帮/猿辅导等"},
        }
    },
    "金融": {
        "description": "薪资高但门槛也高",
        "base_salary": 22000,
        "growth_rate": 0.10,
        "premium_skills": ["风控", "量化", "区块链", "合规"],
        "sub_industries": {
            "银行": {"multiplier": 0.95, "description": "国有大行/股份制银行"},
            "证券": {"multiplier": 1.10, "description": "中信/华泰/中金等"},
            "基金": {"multiplier": 1.15, "description": "公募/私募基金"},
            "保险": {"multiplier": 0.85, "description": "平安/太保等"},
            "信托": {"multiplier": 1.05, "description": "中信信托/平安信托等"},
        }
    },
    "通信/设备商": {
        "description": "技术导向，稳定但增长慢",
        "base_salary": 20000,
        "growth_rate": 0.08,
        "premium_skills": ["5G", "嵌入式", "芯片", "通信协议"],
        "sub_industries": {
            "运营商": {"multiplier": 0.85, "description": "移动/联通/电信"},
            "设备商": {"multiplier": 1.05, "description": "华为/中兴/爱立信等"},
            "终端": {"multiplier": 1.00, "description": "小米/OPPO/VIVO等"},
        }
    },
    "制造业": {
        "description": "薪资偏低但稳定",
        "base_salary": 15000,
        "growth_rate": 0.08,
        "premium_skills": ["自动化", "PLC", "MES", "工业互联网"],
        "sub_industries": {
            "汽车": {"multiplier": 1.05, "description": "主机厂/零部件"},
            "电子": {"multiplier": 0.95, "description": "富士康/比亚迪等"},
            "医药": {"multiplier": 1.10, "description": "药明康德/恒瑞等"},
            "新能源": {"multiplier": 1.15, "description": "宁德时代/隆基等"},
        }
    },
    "咨询/专业服务": {
        "description": "成长快但压力大",
        "base_salary": 18000,
        "growth_rate": 0.12,
        "premium_skills": ["项目管理", "咨询方法论", "行业洞察"],
        "sub_industries": {
            "咨询": {"multiplier": 1.00, "description": "MBB/四大等"},
            "律所": {"multiplier": 1.10, "description": "红圈所/外资所"},
            "会计": {"multiplier": 0.90, "description": "四大/本土所"},
        }
    },
    "医疗健康": {
        "description": "政策利好，前景好",
        "base_salary": 18000,
        "growth_rate": 0.12,
        "premium_skills": ["医疗信息化", "AI诊断", "临床数据"],
        "sub_industries": {
            "药企": {"multiplier": 1.05, "description": "恒瑞/百济神州等"},
            "器械": {"multiplier": 1.00, "description": "迈瑞/微创等"},
            "互联网医疗": {"multiplier": 1.10, "description": "京东健康/平安好医生等"},
        }
    },
    "教育培训": {
        "description": "双减政策后洗牌严重",
        "base_salary": 14000,
        "growth_rate": 0.05,
        "premium_skills": ["课程设计", "教学运营", "AI教育"],
        "sub_industries": {
            "K12教育": {"multiplier": 0.70, "description": "受限较多"},
            "职业教育": {"multiplier": 1.00, "description": "达内/传智等"},
            "语言培训": {"multiplier": 0.95, "description": "成人英语等"},
        }
    },
    "房地产": {
        "description": "寒冬期，不建议新人入行",
        "base_salary": 16000,
        "growth_rate": 0.02,
        "premium_skills": ["数据分析", "智慧地产", "BIM"],
        "sub_industries": {
            "开发商": {"multiplier": 0.85, "description": "万科/保利等"},
            "中介": {"multiplier": 0.80, "description": "贝壳/链家等"},
            "物业": {"multiplier": 0.75, "description": "碧桂园服务等"},
        }
    },
}

# 职位类型薪资系数
JOB_TYPE_SALARY = {
    # 技术序列
    "技术实习生": 0.35,
    "初级工程师": 0.60,
    "工程师": 0.80,
    "高级工程师": 1.00,
    "资深工程师": 1.30,
    "专家": 1.60,
    "高级专家": 1.90,
    "技术总监": 2.20,
    "CTO": 4.00,
    
    # 产品序列
    "产品实习生": 0.40,
    "产品助理": 0.55,
    "产品经理": 0.85,
    "高级产品经理": 1.10,
    "资深产品经理": 1.35,
    "产品总监": 2.00,
    
    # 设计序列
    "设计实习生": 0.40,
    "UI设计师": 0.70,
    "高级UI设计师": 0.95,
    "UI专家": 1.20,
    "设计总监": 1.80,
    
    # 运营序列
    "运营专员": 0.60,
    "运营经理": 0.85,
    "高级运营经理": 1.10,
    "运营总监": 1.70,
    
    # 管理序列
    "团队负责人": 1.30,
    "部门经理": 1.50,
    "高级经理": 1.80,
    "总监": 2.20,
    "VP": 3.50,
}

# 城市薪资系数
CITY_SALARY_COEFFICIENT = {
    "北京": 1.00,
    "上海": 1.00,
    "深圳": 1.00,
    "广州": 0.88,
    "杭州": 0.92,
    "南京": 0.82,
    "成都": 0.75,
    "武汉": 0.73,
    "西安": 0.72,
    "苏州": 0.82,
    "天津": 0.78,
    "重庆": 0.72,
    "长沙": 0.73,
    "郑州": 0.70,
    "青岛": 0.76,
    "大连": 0.78,
    "厦门": 0.80,
    "福州": 0.76,
    "宁波": 0.84,
    "无锡": 0.82,
    "合肥": 0.72,
    "昆明": 0.70,
    "沈阳": 0.72,
    "济南": 0.74,
    "东莞": 0.80,
    "珠海": 0.82,
    "佛山": 0.76,
    "石家庄": 0.68,
    "南昌": 0.68,
    "贵阳": 0.66,
    "太原": 0.70,
    "兰州": 0.66,
    "海口": 0.70,
    "哈尔滨": 0.70,
    "长春": 0.68,
    "乌鲁木齐": 0.68,
    "呼和浩特": 0.68,
    "香港": 1.25,
    "澳门": 1.15,
}

# 技能薪资溢价
SKILL_SALARY_PREMIUM = {
    "AI/机器学习": 0.25,
    "深度学习": 0.25,
    "大模型/LLM": 0.30,
    "云原生/Kubernetes": 0.20,
    "分布式系统": 0.22,
    "架构设计": 0.25,
    "微服务": 0.15,
    "大数据/Hadoop": 0.20,
    "流计算/Flink": 0.22,
    "安全/网络安全": 0.20,
    "DevOps/自动化": 0.15,
    "区块链": 0.18,
    "音视频/流媒体": 0.18,
    "5G/通信": 0.15,
    "嵌入式/物联网": 0.15,
    "芯片/IC设计": 0.25,
    "量化交易": 0.30,
    "风控模型": 0.20,
}

# 编程语言薪资排行
LANGUAGE_SALARY = {
    "Rust": 0.25,
    "Go": 0.20,
    "Kotlin": 0.18,
    "Python": 0.15,
    "Swift": 0.15,
    "Scala": 0.15,
    "TypeScript": 0.10,
    "Java": 0.08,
    "C++": 0.10,
    "C#": 0.05,
    "JavaScript": 0.05,
    "PHP": -0.05,
    "Ruby": 0.02,
}


class SalaryReportGenerator:
    """薪资报告生成器"""
    
    def __init__(self):
        self.industry_data = INDUSTRY_SALARY_DATA
        self.job_type_salary = JOB_TYPE_SALARY
        self.city_coefficient = CITY_SALARY_COEFFICIENT
        self.skill_premium = SKILL_SALARY_PREMIUM
        self.language_premium = LANGUAGE_SALARY
    
    def generate_report(
        self,
        keyword: Optional[str] = None,
        industry: Optional[str] = None,
        city: Optional[str] = None,
        job_level: Optional[str] = None,
        skills: Optional[List[str]] = None,
        experience_years: int = 3
    ) -> Dict:
        """
        生成行业薪资报告
        
        Args:
            keyword: 搜索关键词（如：Java开发、数据分析）
            industry: 行业（互联网/金融/通信等）
            city: 城市
            job_level: 职级
            skills: 技能列表
            experience_years: 工作年限
        
        Returns:
            薪资分析报告
        """
        report = {
            "meta": {
                "generated_at": datetime.now().isoformat(),
                "keyword": keyword,
                "industry": industry,
                "city": city,
            },
            "market_overview": {},
            "salary_breakdown": {},
            "skill_premium": {},
            "city_comparison": {},
            "recommendations": {},
        }
        
        # 1. 市场概览
        report["market_overview"] = self._get_market_overview(
            keyword, industry, city, experience_years
        )
        
        # 2. 薪资明细
        report["salary_breakdown"] = self._calculate_salary_breakdown(
            industry, city, job_level, skills, experience_years
        )
        
        # 3. 技能溢价分析
        report["skill_premium"] = self._analyze_skill_premium(skills)
        
        # 4. 城市对比
        if city:
            report["city_comparison"] = self._compare_cities(city)
        
        # 5. 建议
        report["recommendations"] = self._generate_recommendations(
            report["salary_breakdown"], skills
        )
        
        return report
    
    def _get_market_overview(
        self,
        keyword: Optional[str],
        industry: Optional[str],
        city: Optional[str],
        experience_years: int
    ) -> Dict:
        """获取市场概览"""
        # 确定行业
        target_industry = industry or "互联网"
        industry_info = self.industry_data.get(target_industry, self.industry_data["互联网"])
        
        # 确定城市系数
        city_name = city or "北京"
        city_coeff = self.city_coefficient.get(city_name, 0.85)
        
        # 计算基础薪资
        base = industry_info["base_salary"] * city_coeff
        
        # 应用经验系数
        exp_coeff = self._get_experience_multiplier(experience_years)
        base_salary = base * exp_coeff
        
        # 市场分位数
        percentiles = {
            "p25": int(base_salary * 0.75),
            "p50": int(base_salary),
            "p75": int(base_salary * 1.3),
            "p90": int(base_salary * 1.6),
        }
        
        overview = {
            "industry": target_industry,
            "industry_description": industry_info["description"],
            "city": city_name,
            "city_coefficient": city_coeff,
            "experience_years": experience_years,
            "experience_coefficient": exp_coeff,
            "base_salary": int(base_salary),
            "market_percentiles": percentiles,
            "growth_rate": industry_info["growth_rate"],
            "hot_skills": industry_info.get("premium_skills", [])[:5],
            "market_trend": self._get_market_trend(target_industry),
        }
        
        return overview
    
    def _get_experience_multiplier(self, years: int) -> float:
        """根据工作年限计算系数"""
        if years <= 0:
            return 0.35  # 实习
        elif years < 1:
            return 0.50  # 1年以下
        elif years < 2:
            return 0.60  # 1-2年
        elif years < 3:
            return 0.75  # 2-3年
        elif years < 5:
            return 0.90  # 3-5年
        elif years < 8:
            return 1.15  # 5-8年
        elif years < 10:
            return 1.40  # 8-10年
        else:
            return 1.60  # 10年以上
    
    def _get_market_trend(self, industry: str) -> str:
        """获取市场趋势"""
        trends = {
            "互联网": "📈 增长放缓但薪资仍领先，AI方向火热",
            "金融": "📊 稳定增长，金融科技方向薪资上涨",
            "通信/设备商": "📉 传统岗位薪资平稳，5G/芯片方向紧缺",
            "制造业": "📈 数字化转型带动薪资上涨",
            "医疗健康": "📈 政策利好，行业薪资持续上涨",
            "教育培训": "📉 双减影响持续，行业洗牌中",
            "房地产": "📉 寒冬期，不建议新人入行",
            "咨询/专业服务": "📊 稳定增长，晋升透明",
        }
        return trends.get(industry, "📊 市场平稳")
    
    def _calculate_salary_breakdown(
        self,
        industry: Optional[str],
        city: Optional[str],
        job_level: Optional[str],
        skills: Optional[List[str]],
        experience_years: int
    ) -> Dict:
        """计算薪资明细"""
        # 基础薪资
        target_industry = industry or "互联网"
        industry_info = self.industry_data.get(target_industry, self.industry_data["互联网"])
        city_name = city or "北京"
        city_coeff = self.city_coefficient.get(city_name, 0.85)
        
        base = industry_info["base_salary"] * city_coeff
        
        breakdown = {
            "base_salary": int(base),
            "factors": {
                "industry": {
                    "name": target_industry,
                    "coefficient": 1.0,
                    "impact": 0
                },
                "city": {
                    "name": city_name,
                    "coefficient": city_coeff,
                    "impact": 0
                },
                "experience": {
                    "years": experience_years,
                    "coefficient": self._get_experience_multiplier(experience_years),
                    "impact": 0
                }
            },
            "adjustments": {
                "skill_premium": 0,
                "language_premium": 0,
                "job_level_premium": 0,
            },
            "final_salary": 0
        }
        
        # 计算各项影响
        breakdown["factors"]["industry"]["impact"] = int(base * 0.1) if target_industry == "互联网" else 0
        breakdown["factors"]["city"]["impact"] = int(base * (city_coeff - 1))
        breakdown["factors"]["experience"]["impact"] = int(base * (breakdown["factors"]["experience"]["coefficient"] - 0.8))
        
        # 技能溢价
        if skills:
            skill_premium = 0
            for skill in skills:
                for premium_skill, premium in self.skill_premium.items():
                    if premium_skill.lower() in skill.lower():
                        skill_premium += base * premium
                        breakdown["adjustments"]["skill_premium"] = int(skill_premium)
            
            # 编程语言溢价
            for skill in skills:
                for lang, premium in self.language_premium.items():
                    if lang.lower() in skill.lower():
                        breakdown["adjustments"]["language_premium"] = int(base * premium)
        
        # 职级溢价
        if job_level:
            level_coeff = self.job_type_salary.get(job_level, 1.0)
            breakdown["adjustments"]["job_level_premium"] = int(base * (level_coeff - 1))
        
        # 最终薪资
        exp_multiplier = breakdown["factors"]["experience"]["coefficient"]
        total_multiplier = (
            exp_multiplier +
            breakdown["adjustments"]["skill_premium"] / base +
            breakdown["adjustments"]["language_premium"] / base +
            breakdown["adjustments"]["job_level_premium"] / base
        )
        breakdown["final_salary"] = int(base * total_multiplier)
        breakdown["annual_salary"] = breakdown["final_salary"] * 12
        
        return breakdown
    
    def _analyze_skill_premium(self, skills: Optional[List[str]]) -> Dict:
        """分析技能溢价"""
        if not skills:
            return {"message": "未提供技能列表"}
        
        analyzed = []
        
        for skill in skills:
            premium_amount = 0
            premium_percent = 0
            matched = False
            
            for premium_skill, premium in self.skill_premium.items():
                if premium_skill.lower() in skill.lower():
                    premium_amount = int(25000 * premium)
                    premium_percent = premium
                    matched = True
                    break
            
            if not matched:
                for lang, premium in self.language_premium.items():
                    if lang.lower() in skill.lower():
                        premium_amount = int(25000 * premium)
                        premium_percent = premium
                        matched = True
                        break
            
            analyzed.append({
                "skill": skill,
                "premium": f"+{int(premium_percent * 100)}%" if premium_percent > 0 else "基准",
                "premium_amount": premium_amount,
                "category": "🔥 热招技能" if premium_percent >= 0.20 else "📈 溢价技能" if premium_percent > 0 else "📊 常规技能"
            })
        
        # 按溢价排序
        analyzed.sort(key=lambda x: x["premium_amount"], reverse=True)
        
        return {
            "total_skills": len(analyzed),
            "skills": analyzed,
            "total_premium": sum(s["premium_amount"] for s in analyzed),
            "top_skills": [s["skill"] for s in analyzed[:3]]
        }
    
    def _compare_cities(self, city: str) -> Dict:
        """对比城市薪资"""
        target_coeff = self.city_coefficient.get(city, 0.85)
        
        comparisons = []
        for c, coeff in sorted(self.city_coefficient.items(), key=lambda x: x[1], reverse=True):
            diff = (coeff - target_coeff) * 100
            comparisons.append({
                "city": c,
                "coefficient": coeff,
                "difference": f"+{diff:.1f}%" if diff > 0 else f"{diff:.1f}%",
                "avg_salary": int(25000 * coeff)
            })
        
        # 只返回前20个最相关的城市
        top_cities = [c for c in comparisons if c["city"] != city][:15]
        
        # 找同类城市
        similar = [c for c in comparisons if 0.9 <= c["coefficient"] / target_coeff <= 1.1 and c["city"] != city][:5]
        
        return {
            "target_city": city,
            "target_coefficient": target_coeff,
            "ranking": comparisons.index(next((c for c in comparisons if c["city"] == city), comparisons[0])) + 1,
            "total_cities": len(comparisons),
            "similar_cities": similar,
            "all_cities": top_cities
        }
    
    def _generate_recommendations(
        self,
        salary_breakdown: Dict,
        skills: Optional[List[str]]
    ) -> Dict:
        """生成求职建议"""
        recommendations = {
            "salary_expectation": {
                "conservative": salary_breakdown["final_salary"] * 0.9,
                "reasonable": salary_breakdown["final_salary"],
                "aggressive": int(salary_breakdown["final_salary"] * 1.15)
            },
            "negotiation_tips": [],
            "career_suggestions": []
        }
        
        # 谈判技巧
        if salary_breakdown["adjustments"]["skill_premium"] > 0:
            recommendations["negotiation_tips"].append(
                "你的技能栈有较高溢价，面试时可以强调"
            )
        
        recommendations["negotiation_tips"].extend([
            "提前了解目标公司薪资范围（脉脉/Glassdoor）",
            "准备好可接受的底线薪资和理想薪资",
            "可以尝试争取股票期权或其他福利弥补薪资差距"
        ])
        
        # 职业建议
        if skills:
            hot_skills = [s for s in skills if any(h in s for h in ["AI", "大模型", "云原生", "架构"])]
            if hot_skills:
                recommendations["career_suggestions"].append(
                    f"🔥 {', '.join(hot_skills)} 方向火热，持续深耕"
                )
        
        recommendations["career_suggestions"].extend([
            "关注行业薪资报告，每年更新期望",
            "考虑城市因素，一线城市薪资更高但成本也高",
            "跳槽涨幅一般在15-30%为宜，避免过大期望"
        ])
        
        return recommendations


def generate_salary_report(
    keyword: Optional[str] = None,
    industry: Optional[str] = None,
    city: Optional[str] = None,
    job_level: Optional[str] = None,
    skills: Optional[List[str]] = None,
    experience_years: int = 3
) -> Dict:
    """快速生成薪资报告"""
    generator = SalaryReportGenerator()
    return generator.generate_report(
        keyword=keyword,
        industry=industry,
        city=city,
        job_level=job_level,
        skills=skills,
        experience_years=experience_years
    )


def format_salary_report_text(report: Dict) -> str:
    """格式化薪资报告为文本"""
    overview = report.get("market_overview", {})
    breakdown = report.get("salary_breakdown", {})
    skill_premium = report.get("skill_premium", {})
    city_compare = report.get("city_comparison", {})
    recommendations = report.get("recommendations", {})
    
    lines = [
        f"\n{'='*60}",
        f"📊 行业薪资报告",
        f"{'='*60}",
        f"📅 生成时间: {report['meta']['generated_at'][:10]}",
        f"🔍 关键词: {report['meta']['keyword'] or overview.get('industry', '通用')}",
        f"🏙️  目标城市: {overview.get('city', '北京')}",
        f"💼 工作年限: {overview.get('experience_years', 3)}年",
        f"",
        f"{'='*60}",
        f"📈 市场概览",
        f"{'='*60}",
        f"🏭 行业: {overview.get('industry', '')}",
        f"   {overview.get('industry_description', '')}",
        f"📊 市场趋势: {overview.get('market_trend', '')}",
        f"📈 年增长率: {overview.get('growth_rate', 0)*100:.0f}%",
        f"🔥 热招技能: {', '.join(overview.get('hot_skills', [])[:5])}",
        f"",
        f"{'='*60}",
        f"💰 薪资明细",
        f"{'='*60}",
        f"   基础薪资（月）: {breakdown.get('base_salary', 0):,}元",
        f"   最终薪资（月）: {breakdown.get('final_salary', 0):,}元",
        f"   年薪: {breakdown.get('annual_salary', 0):,}元",
        f"",
        f"   📊 市场分位数:",
        f"   • 25分位: {overview.get('market_percentiles', {}).get('p25', 0):,}元",
        f"   • 50分位: {overview.get('market_percentiles', {}).get('p50', 0):,}元",
        f"   • 75分位: {overview.get('market_percentiles', {}).get('p75', 0):,}元",
        f"   • 90分位: {overview.get('market_percentiles', {}).get('p90', 0):,}元",
    ]
    
    # 影响因素
    factors = breakdown.get("factors", {})
    lines.append(f"")
    lines.append(f"   📉 薪资影响因素:")
    lines.append(f"   • 行业系数: {factors.get('industry', {}).get('name', '')} = 1.0")
    lines.append(f"   • 城市系数: {factors.get('city', {}).get('name', '')} = {factors.get('city', {}).get('coefficient', 1):.2f}")
    lines.append(f"   • 经验系数: {factors.get('experience', {}).get('years', 0)}年 = {factors.get('experience', {}).get('coefficient', 1):.2f}")
    
    # 技能溢价
    if skill_premium.get("skills"):
        lines.append(f"")
        lines.append(f"{'='*60}")
        lines.append(f"⚡ 技能溢价分析")
        lines.append(f"{'='*60}")
        for s in skill_premium.get("skills", [])[:5]:
            lines.append(f"   {s['category']}")
            lines.append(f"   • {s['skill']}: {s['premium']} (约+{s['premium_amount']:,}元/月)")
        lines.append(f"")
        lines.append(f"   📊 技能总溢价: +{skill_premium.get('total_premium', 0):,}元/月")
    
    # 城市对比
    if city_compare:
        lines.append(f"")
        lines.append(f"{'='*60}")
        lines.append(f"🏙️ 城市薪资对比")
        lines.append(f"{'='*60}")
        lines.append(f"   目标城市排名: 第{city_compare.get('ranking', '-')}/{city_compare.get('total_cities', '-')}名")
        lines.append(f"   相似薪资城市: {', '.join([c['city'] for c in city_compare.get('similar_cities', [])[:3]])}")
    
    # 求职建议
    if recommendations:
        lines.append(f"")
        lines.append(f"{'='*60}")
        lines.append(f"💡 求职建议")
        lines.append(f"{'='*60}")
        
        expectation = recommendations.get("salary_expectation", {})
        lines.append(f"   🎯 薪资期望参考:")
        lines.append(f"   • 保守: {expectation.get('conservative', 0):,}元/月")
        lines.append(f"   • 合理: {expectation.get('reasonable', 0):,}元/月")
        lines.append(f"   • 进取: {expectation.get('aggressive', 0):,}元/月")
        
        lines.append(f"")
        lines.append(f"   📝 谈判技巧:")
        for tip in recommendations.get("negotiation_tips", [])[:3]:
            lines.append(f"   • {tip}")
        
        lines.append(f"")
        lines.append(f"   🚀 职业发展:")
        for suggestion in recommendations.get("career_suggestions", [])[:3]:
            lines.append(f"   • {suggestion}")
    
    lines.append(f"{'='*60}")
    
    return "\n".join(lines)


def get_industry_list() -> List[Dict]:
    """获取所有行业列表"""
    return [
        {
            "industry": name,
            "description": info["description"],
            "base_salary": info["base_salary"],
            "growth_rate": f"{info['growth_rate']*100:.0f}%",
            "premium_skills": info.get("premium_skills", [])[:3]
        }
        for name, info in INDUSTRY_SALARY_DATA.items()
    ]


def get_city_ranking() -> List[Dict]:
    """获取城市薪资排行榜"""
    return [
        {"rank": i+1, "city": city, "coefficient": coeff, "avg_salary": int(25000 * coeff)}
        for i, (city, coeff) in enumerate(
            sorted(CITY_SALARY_COEFFICIENT.items(), key=lambda x: x[1], reverse=True)
        )
    ]


if __name__ == "__main__":
    # 测试
    print("生成薪资报告...")
    
    report = generate_salary_report(
        keyword="后端开发",
        industry="互联网",
        city="北京",
        job_level="高级工程师",
        skills=["Python", "Go", "分布式系统", "K8s", "MySQL"],
        experience_years=5
    )
    
    print(format_salary_report_text(report))
    
    print("\n\n行业列表：")
    for ind in get_industry_list():
        print(f"  {ind['industry']}: 基准{ind['base_salary']:,}元, 增长{ind['growth_rate']}")
    
    print("\n\n城市排行榜（前10）：")
    for city in get_city_ranking()[:10]:
        print(f"  {city['rank']}. {city['city']}: {city['avg_salary']:,}元/月")