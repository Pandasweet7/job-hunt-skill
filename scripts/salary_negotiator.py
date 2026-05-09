"""
薪资谈判建议模块
基于市场数据和候选人背景，提供谈判策略建议
"""

import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime


# 城市薪资系数（相对于一线城市）
CITY_SALARY_COEFFICIENT = {
    "北京": 1.0,
    "上海": 1.0,
    "深圳": 1.0,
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
    "济南": 0.74,
    "东莞": 0.80,
    "珠海": 0.82,
    "佛山": 0.76,
    "宁波": 0.84,
    "无锡": 0.82,
    "合肥": 0.72,
    "昆明": 0.70,
    "沈阳": 0.72,
    "南昌": 0.68,
    "贵阳": 0.66,
    "太原": 0.70,
    "石家庄": 0.68,
    "兰州": 0.66,
    "海口": 0.70,
    "乌鲁木齐": 0.68,
    "呼和浩特": 0.68,
    "哈尔滨": 0.70,
    "长春": 0.68,
    "香港": 1.20,
    "澳门": 1.10,
}

# 行业薪资系数
INDUSTRY_SALARY_COEFFICIENT = {
    "互联网": 1.0,
    "金融科技": 1.15,
    "银行/证券": 1.10,
    "保险": 0.90,
    "医疗健康": 0.95,
    "教育培训": 0.85,
    "制造业": 0.88,
    "房地产": 0.90,
    "通信/设备商": 0.95,
    "政府/央企": 0.85,
    "咨询/专业服务": 0.92,
    "游戏": 1.05,
    "电商": 0.95,
    "企业服务/SaaS": 0.92,
}

# 公司规模薪资系数
COMPANY_SIZE_COEFFICIENT = {
    "10000人以上": 1.10,  # 超大型企业
    "5000-10000人": 1.05,
    "1000-5000人": 1.0,
    "500-1000人": 0.95,
    "100-500人": 0.90,
    "100人以下": 0.85,  # 初创公司
}

# 职级薪资系数（相对于初级）
LEVEL_SALARY_COEFFICIENT = {
    "intern": 0.40,      # 实习
    "entry": 0.65,       # 初级的
    "junior": 0.80,      # 初级（1-2年）
    "mid": 1.0,          # 中级（3-5年）
    "senior": 1.30,      # 高级（5-8年）
    "lead": 1.60,        # 主管/Lead
    "manager": 1.80,     # 经理
    "senior_manager": 2.20,  # 高级经理
    "director": 2.60,   # 总监
    "vp": 3.50,         # 副总裁
}

# 核心技术标签溢价（%）
SKILL_PREMIUM = {
    "架构设计": 25,
    "分布式系统": 20,
    "云原生": 18,
    "AI/机器学习": 22,
    "大数据": 20,
    "安全": 18,
    "DevOps": 15,
    "Kubernetes": 15,
    "微服务": 12,
}


class SalaryNegotiationAdvisor:
    """薪资谈判顾问"""
    
    def __init__(self):
        self.city_coeff = CITY_SALARY_COEFFICIENT
        self.industry_coeff = INDUSTRY_SALARY_COEFFICIENT
        self.company_coeff = COMPANY_SIZE_COEFFICIENT
        self.level_coeff = LEVEL_SALARY_COEFFICIENT
        self.skill_premium = SKILL_PREMIUM
    
    def analyze(
        self,
        job: Dict,
        resume: Optional[Dict] = None,
        current_salary: Optional[int] = None,
        target_salary: Optional[int] = None
    ) -> Dict:
        """
        综合分析薪资谈判策略
        
        Args:
            job: 职位信息（包含薪资范围、公司信息等）
            resume: 简历信息（可选）
            current_salary: 当前薪资（元/月，可选）
            target_salary: 目标薪资（元/月，可选）
        
        Returns:
            薪资分析和建议
        """
        analysis = {
            "job_salary_range": self._parse_job_salary(job),
            "market_analysis": {},
            "candidate_position": {},
            "negotiation_strategy": {},
            "talk_points": [],
            "final_recommendation": {}
        }
        
        # 1. 解析职位薪资范围
        salary_range = analysis["job_salary_range"]
        
        # 2. 市场分析
        market_data = self._analyze_market(job)
        analysis["market_analysis"] = market_data
        
        # 3. 候选人定位
        if resume or current_salary:
            candidate = self._analyze_candidate(job, resume, current_salary)
            analysis["candidate_position"] = candidate
        
        # 4. 谈判策略
        strategy = self._generate_strategy(
            salary_range, 
            market_data, 
            analysis.get("candidate_position", {}),
            target_salary
        )
        analysis["negotiation_strategy"] = strategy
        
        # 5. 话术建议
        analysis["talk_points"] = self._generate_talk_points(strategy)
        
        # 6. 最终建议
        analysis["final_recommendation"] = self._generate_final_recommendation(
            salary_range, strategy, target_salary
        )
        
        return analysis
    
    def _parse_job_salary(self, job: Dict) -> Dict:
        """解析职位薪资范围"""
        salary_text = job.get('salary', '面议')
        
        # 提取薪资数值
        import re
        numbers = re.findall(r'(\d+)', salary_text.replace('k', '000').replace('K', '000'))
        
        result = {
            "raw_text": salary_text,
            "min_monthly": 0,
            "max_monthly": 0,
            "min_annual": 0,
            "max_annual": 0,
            "is_negotiable": "面议" in salary_text or "面谈" in salary_text
        }
        
        if len(numbers) >= 2:
            # 有明确范围
            result["min_monthly"] = int(numbers[0])
            result["max_monthly"] = int(numbers[1])
            # 假设12个月
            result["min_annual"] = result["min_monthly"] * 12
            result["max_annual"] = result["max_monthly"] * 12
        elif len(numbers) == 1:
            # 只有单个数字
            result["min_monthly"] = int(numbers[0])
            result["max_monthly"] = int(numbers[0])
            result["min_annual"] = result["min_monthly"] * 12
            result["max_annual"] = result["max_monthly"] * 12
        
        return result
    
    def _analyze_market(self, job: Dict) -> Dict:
        """分析市场薪资水平"""
        city = job.get('city', '北京')
        company = job.get('company', '')
        industry = job.get('companyType', job.get('industry', '互联网'))
        title = job.get('title', '')
        
        # 获取各项系数
        city_coeff = self.city_coeff.get(city, 0.85)
        industry_coeff = self.industry_coeff.get(industry, 1.0)
        company_size = job.get('companySize', '1000-5000人')
        company_coeff = self._get_company_size_coeff(company_size)
        
        # 估算职位级别
        level = self._estimate_level(title)
        level_coeff = self.level_coeff.get(level, 1.0)
        
        # 计算综合系数
        total_coeff = city_coeff * industry_coeff * company_coeff * level_coeff
        
        # 基准薪资（基于中级开发工程师）
        base_salary = 25000  # 一线城市互联网中级
        
        market_range = {
            "city": city,
            "city_coefficient": city_coeff,
            "industry": industry,
            "industry_coefficient": industry_coeff,
            "company_size_coefficient": company_coeff,
            "estimated_level": level,
            "level_coefficient": level_coeff,
            "composite_coefficient": round(total_coeff, 3),
            "estimated_market_salary": {
                "monthly_min": int(base_salary * total_coeff * 0.85),
                "monthly_max": int(base_salary * total_coeff * 1.15),
                "monthly_avg": int(base_salary * total_coeff),
            }
        }
        
        return market_range
    
    def _get_company_size_coeff(self, size_text: str) -> float:
        """根据公司规模文本获取系数"""
        for size, coeff in self.company_coeff.items():
            if size in size_text:
                return coeff
        return 1.0
    
    def _estimate_level(self, title: str) -> str:
        """根据职位标题估算级别"""
        title_lower = title.lower()
        
        if any(kw in title_lower for kw in ['实习', 'intern']):
            return 'intern'
        elif any(kw in title_lower for kw in ['初级', '助理', 'assistant']):
            return 'entry'
        elif any(kw in title_lower for kw in ['1-3年', '1-2年']):
            return 'junior'
        elif any(kw in title_lower for kw in ['高级', ' senior']):
            return 'senior'
        elif any(kw in title_lower for kw in ['主管', 'lead', 'leader']):
            return 'lead'
        elif any(kw in title_lower for kw in ['经理', 'manager']):
            return 'manager'
        elif any(kw in title_lower for kw in ['总监', 'director']):
            return 'director'
        elif any(kw in title_lower for kw in ['VP', '副总', 'CTO', 'CFO']):
            return 'vp'
        else:
            return 'mid'  # 默认中级
    
    def _analyze_candidate(
        self, 
        job: Dict, 
        resume: Optional[Dict], 
        current_salary: Optional[int]
    ) -> Dict:
        """分析候选人薪资定位"""
        result = {}
        
        # 如果有简历，分析技能溢价
        if resume:
            skills = resume.get('skills', [])
            premium = 0
            premium_skills = []
            
            for skill in skills:
                category = skill.get('category', '')
                if category in self.skill_premium:
                    premium += self.skill_premium[category]
                    premium_skills.append(category)
            
            result["skill_premium_pct"] = min(premium, 30)  # 最高30%溢价
            result["premium_skills"] = premium_skills
        
        # 当前薪资
        if current_salary:
            result["current_monthly"] = current_salary
            result["current_annual"] = current_salary * 12
            
            # 估算涨幅
            job_range = self._parse_job_salary(job)
            if job_range["min_monthly"] > 0:
                raise_pct = (job_range["min_monthly"] - current_salary) / current_salary * 100
                result["expected_raise_pct"] = round(raise_pct, 1)
        
        # 工作经验
        if resume:
            years = resume.get('yearsOfExperience', 0)
            result["years_of_experience"] = years
            
            # 经验年限建议
            if years < 2:
                result["experience_level"] = "初级"
                result["salary_expectation"] = "市场水平的80-100%"
            elif years < 5:
                result["experience_level"] = "中级"
                result["salary_expectation"] = "市场水平的100-120%"
            else:
                result["experience_level"] = "高级"
                result["salary_expectation"] = "市场水平的120-150%"
        
        return result
    
    def _generate_strategy(
        self,
        salary_range: Dict,
        market_data: Dict,
        candidate_data: Dict,
        target_salary: Optional[int]
    ) -> Dict:
        """生成谈判策略"""
        strategy = {
            "recommended_salary": 0,
            "target_range": {},
            "walk_away_price": 0,
            "strategy_type": "",
            "key_points": []
        }
        
        # 计算推荐薪资
        market_avg = market_data.get("estimated_market_salary", {}).get("monthly_avg", 25000)
        job_max = salary_range.get("max_monthly", 0)
        
        if target_salary:
            # 用户指定了目标
            recommended = target_salary
        elif job_max > 0:
            # 职位有薪资范围，取中上
            recommended = int((market_avg + job_max) / 2)
        else:
            recommended = int(market_avg * 1.1)
        
        # 应用候选人溢价
        if candidate_data.get("skill_premium_pct"):
            premium = candidate_data["skill_premium_pct"]
            recommended = int(recommended * (1 + premium / 100))
        
        strategy["recommended_salary"] = recommended
        
        # 目标区间
        strategy["target_range"] = {
            "lower": int(recommended * 0.9),
            "target": recommended,
            "upper": min(int(recommended * 1.15), job_max if job_max else int(recommended * 1.5))
        }
        
        # 底线价格（低于这个就不去）
        job_min = salary_range.get("min_monthly", 0)
        if job_min > 0:
            strategy["walk_away_price"] = int(job_min * 0.85)
        else:
            strategy["walk_away_price"] = int(market_avg * 0.8)
        
        # 策略类型
        if job_max > recommended * 1.2:
            strategy["strategy_type"] = "进取型 - 职位预算充足，可以大胆要价"
            strategy["key_points"] = [
                "该公司对该岗位预算充足",
                "你的技能有溢价空间",
                "建议报高于市场价15-20%的数字",
                "预留谈判空间"
            ]
        elif job_min < recommended < job_max:
            strategy["strategy_type"] = "平衡型 - 处于合理区间"
            strategy["key_points"] = [
                "你的期望在职位范围内",
                "可以尝试争取在薪资范围中上区间",
                "强调你的独特价值"
            ]
        else:
            strategy["strategy_type"] = "保守型 - 需要谨慎谈判"
            strategy["key_points"] = [
                "你的期望可能超出预算",
                "可以尝试争取其他福利补偿",
                "考虑总包（工资+奖金+股票）",
                "准备好接受中等薪资"
            ]
        
        return strategy
    
    def _generate_talk_points(self, strategy: Dict) -> List[str]:
        """生成谈判话术"""
        recommended = strategy["recommended_salary"]
        target_range = strategy["target_range"]
        
        talk_points = [
            {
                "scenario": "开场报价",
                "example": f"基于我的经验和市场调研，我的期望薪资是{recommended//1000}K/月（年薪{recommended*12//10000}万左右）。",
                "note": "不要先开口报价，让对方先出价"
            },
            {
                "scenario": "对方出价低于期望",
                "example": f"我理解公司的预算考虑。我的技能在{', '.join(strategy.get('key_points', [])[:2])}方面有独特优势，而且我了解到市场上类似岗位的中位薪资在{target_range['target']//1000}K左右。能不能再帮忙争取一下？",
                "note": "用数据和价值来说话"
            },
            {
                "scenario": "谈奖金/福利",
                "example": "如果薪资确实有压力，我希望能通过年终奖、项目奖金或者股票期权来弥补整体收入。",
                "note": "拓宽谈判维度"
            },
            {
                "scenario": "回应最终offer",
                "example": f"感谢公司的诚意。如果能{target_range['upper']//1000}K，我觉得我们可以达成一致。",
                "note": "给双方台阶下"
            },
            {
                "scenario": "需要时间考虑",
                "example": "谢谢你们的offer。能否给我1-2天时间仔细考虑？",
                "note": "不要当场决定"
            }
        ]
        
        return talk_points
    
    def _generate_final_recommendation(
        self,
        salary_range: Dict,
        strategy: Dict,
        target_salary: Optional[int]
    ) -> Dict:
        """生成最终建议"""
        recommendation = {
            "final_salary_suggestion": 0,
            "negotiation_priority": [],
            "alternative_benefits": [],
            "action_items": []
        }
        
        # 建议薪资
        recommendation["final_salary_suggestion"] = strategy["recommended_salary"]
        
        # 谈判优先级
        recommendation["negotiation_priority"] = [
            "1. 基础薪资（最重要）",
            "2. 年终奖/绩效奖金",
            "3. 股票/期权",
            "4. 社保公积金缴纳基数",
            "5. 带薪年假天数",
            "6. 远程办公政策"
        ]
        
        # 可争取的其他福利
        recommendation["alternative_benefits"] = [
            "签字费（Sign-on Bonus）",
            "额外年假",
            "弹性工作制",
            "培训预算",
            "健康保险升级",
            "通讯/交通补贴"
        ]
        
        # 行动清单
        recommendation["action_items"] = [
            "✓ 提前了解该公司薪资水平（脉脉/Glassdoor）",
            "✓ 准备好自己的价值亮点",
            "✓ 准备一个可接受的底线薪资",
            "✓ 练习谈判话术",
            "✓ 准备好Plan B（其他offer）"
        ]
        
        return recommendation


def format_salary_report(analysis: Dict, company: str, title: str) -> str:
    """格式化薪资分析报告"""
    market = analysis.get("market_analysis", {})
    strategy = analysis.get("negotiation_strategy", {})
    recommendation = analysis.get("final_recommendation", {})
    
    lines = [
        f"\n{'='*55}",
        f"💰 薪资谈判分析报告",
        f"{'='*55}",
        f"🏢 公司：{company}",
        f"📝 职位：{title}",
        f"",
        f"📊 市场分析",
        f"{'-'*55}",
        f"   工作城市：{market.get('city', '未知')}（系数：{market.get('city_coefficient', 1.0):.2f}）",
        f"   行业类型：{market.get('industry', '未知')}（系数：{market.get('industry_coefficient', 1.0):.2f}）",
        f"   估算职级：{market.get('estimated_level', 'mid')}",
        f"   市场薪资：{market.get('estimated_market_salary', {}).get('monthly_min', 0)//1000}K - {market.get('estimated_market_salary', {}).get('monthly_max', 0)//1000}K/月",
        f"",
        f"🎯 谈判策略",
        f"{'-'*55}",
        f"   策略类型：{strategy.get('strategy_type', '未知')}",
        f"   建议报价：{strategy.get('recommended_salary', 0)//1000}K/月",
        f"   目标区间：{strategy.get('target_range', {}).get('lower', 0)//1000}K - {strategy.get('target_range', {}).get('upper', 0)//1000}K/月",
        f"   底线薪资：{strategy.get('walk_away_price', 0)//1000}K/月",
    ]
    
    # 关键点
    key_points = strategy.get('key_points', [])
    if key_points:
        lines.append(f"   策略要点：")
        for point in key_points[:3]:
            lines.append(f"     • {point}")
    
    lines.append(f"")
    lines.append(f"💬 谈判话术")
    lines.append(f"{'-'*55}")
    talk_points = analysis.get('talk_points', [])
    for tp in talk_points[:2]:
        lines.append(f"   【{tp['scenario']}】")
        lines.append(f"   \"{tp['example']}\"")
    
    lines.append(f"")
    lines.append(f"✅ 行动建议")
    lines.append(f"{'-'*55}")
    for item in recommendation.get('action_items', [])[:4]:
        lines.append(f"   {item}")
    
    lines.append(f"")
    lines.append(f"🔄 可争取的其他福利")
    lines.append(f"{'-'*55}")
    for benefit in recommendation.get('alternative_benefits', [])[:4]:
        lines.append(f"   • {benefit}")
    
    lines.append(f"{'='*55}")
    lines.append(f"📌 提示：薪资谈判是正常流程，态度专业即可")
    lines.append(f"{'='*55}")
    
    return "\n".join(lines)


if __name__ == "__main__":
    # 测试
    advisor = SalaryNegotiationAdvisor()
    
    test_job = {
        "title": "高级后端开发工程师",
        "company": "某知名互联网公司",
        "city": "北京",
        "salary": "30k-50k",
        "industry": "互联网",
        "companyType": "互联网",
        "companySize": "1000-5000人"
    }
    
    test_resume = {
        "skills": [
            {"category": "架构设计"},
            {"category": "微服务"},
            {"category": "Python"}
        ],
        "yearsOfExperience": 5,
        "education": "本科"
    }
    
    analysis = advisor.analyze(
        test_job,
        resume=test_resume,
        current_salary=25000
    )
    
    print(format_salary_report(analysis, test_job["company"], test_job["title"]))