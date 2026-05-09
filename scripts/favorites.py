"""
职位收藏夹模块
收藏、分类、管理感兴趣的职位
"""

import json
import uuid
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
from common import get_data_dir, load_json_file, save_json_file

logger = logging.getLogger("job-hunter")


FAVORITES_DIR = get_data_dir("favorites")


class JobFavorite:
    """职位收藏数据类"""
    
    def __init__(self):
        self.id = ""              # 唯一标识
        self.job_id = ""          # 原始职位ID
        self.title = ""           # 职位名称
        self.company = ""         # 公司名称
        self.salary = ""          # 薪资
        self.city = ""            # 城市
        self.district = ""        # 区域
        self.source = ""          # 来源平台
        self.source_name = ""     # 来源平台名称
        self.url = ""             # 职位链接
        self.description = ""     # 职位描述
        self.experience = ""      # 经验要求
        self.education = ""       # 学历要求
        self.tags = []            # 标签
        self.relevance_score = 0  # 贴合度
        self.notes = ""           # 用户备注
        self.category = ""        # 分类（面试中/待申请/已申请/offer等）
        self.status = "pending"   # 状态：pending/interviewing/applied/offer/rejected
        self.priority = 1        # 优先级 1-5
        self.created_at = ""      # 收藏时间
        self.updated_at = ""      # 更新时间
        
        # 申请信息
        self.application_date = ""     # 申请时间
        self.application_status = ""   # 申请状态
        self.interview_date = ""       # 面试时间
        self.feedback = ""             # 反馈
        self.salary_offered = ""       # offer薪资
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "id": self.id,
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "salary": self.salary,
            "city": self.city,
            "district": self.district,
            "source": self.source,
            "source_name": self.source_name,
            "url": self.url,
            "description": self.description,
            "experience": self.experience,
            "education": self.education,
            "tags": self.tags,
            "relevance_score": self.relevance_score,
            "notes": self.notes,
            "category": self.category,
            "status": self.status,
            "priority": self.priority,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "application_date": self.application_date,
            "application_status": self.application_status,
            "interview_date": self.interview_date,
            "feedback": self.feedback,
            "salary_offered": self.salary_offered
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'JobFavorite':
        """从字典创建"""
        favorite = cls()
        for key, value in data.items():
            if hasattr(favorite, key):
                setattr(favorite, key, value)
        return favorite
    
    @classmethod
    def from_job(cls, job: Dict) -> 'JobFavorite':
        """从职位信息创建收藏"""
        favorite = cls()
        favorite.id = str(uuid.uuid4())[:8]
        favorite.job_id = job.get('id', favorite.id)
        favorite.title = job.get('title', '')
        favorite.company = job.get('company', '')
        favorite.salary = job.get('salary', '')
        favorite.city = job.get('city', '')
        favorite.district = job.get('district', '')
        favorite.source = job.get('source', '')
        favorite.source_name = job.get('sourceName', job.get('source', ''))
        favorite.url = job.get('url', '')
        favorite.description = job.get('description', '')
        favorite.experience = job.get('experience', '')
        favorite.education = job.get('education', '')
        favorite.tags = job.get('tags', [])
        favorite.relevance_score = job.get('relevanceScore', 0)
        favorite.created_at = datetime.now().isoformat()
        favorite.updated_at = favorite.created_at
        return favorite


class FavoritesManager:
    """收藏夹管理器"""
    
    def __init__(self):
        self.favorites_file = FAVORITES_DIR / "favorites.json"
        self.favorites: Dict[str, JobFavorite] = {}
        self.categories = [
            {"name": "意向岗位", "emoji": "🎯", "color": "#2563EB"},
            {"name": "面试中", "emoji": "💬", "color": "#F59E0B"},
            {"name": "待申请", "emoji": "📝", "color": "#8B5CF6"},
            {"name": "已申请", "emoji": "✅", "color": "#10B981"},
            {"name": "Offer", "emoji": "🏆", "color": "#EF4444"},
            {"name": "已拒绝", "emoji": "❌", "color": "#6B7280"},
        ]
        self._load()
    
    def _load(self):
        fav_list = load_json_file(self.favorites_file, 'favorites')
        for fav_data in fav_list:
            fav = JobFavorite.from_dict(fav_data)
            self.favorites[fav.id] = fav
    
    def _save(self):
        save_json_file(self.favorites_file, 'favorites',
                       [f.to_dict() for f in self.favorites.values()])
    
    def add(self, job: Dict, category: str = "意向岗位", notes: str = "", priority: int = 3) -> JobFavorite:
        """
        添加收藏
        
        Args:
            job: 职位信息
            category: 分类
            notes: 备注
            priority: 优先级 1-5
        
        Returns:
            收藏对象
        """
        # 检查是否已收藏
        existing = self.find_by_job(job)
        if existing:
            return existing
        
        favorite = JobFavorite.from_job(job)
        favorite.category = category
        favorite.notes = notes
        favorite.priority = priority
        
        self.favorites[favorite.id] = favorite
        self._save()
        
        return favorite
    
    def remove(self, favorite_id: str) -> bool:
        """
        移除收藏
        
        Args:
            favorite_id: 收藏ID
        
        Returns:
            是否成功移除
        """
        if favorite_id in self.favorites:
            del self.favorites[favorite_id]
            self._save()
            return True
        return False
    
    def update(self, favorite_id: str, updates: Dict) -> Optional[JobFavorite]:
        """
        更新收藏信息
        
        Args:
            favorite_id: 收藏ID
            updates: 更新内容
        
        Returns:
            更新后的收藏对象
        """
        if favorite_id not in self.favorites:
            return None
        
        favorite = self.favorites[favorite_id]
        for key, value in updates.items():
            if hasattr(favorite, key):
                setattr(favorite, key, value)
        
        favorite.updated_at = datetime.now().isoformat()
        self._save()
        
        return favorite
    
    def get(self, favorite_id: str) -> Optional[JobFavorite]:
        """获取收藏"""
        return self.favorites.get(favorite_id)
    
    def find_by_job(self, job: Dict) -> Optional[JobFavorite]:
        """根据职位信息查找收藏"""
        for fav in self.favorites.values():
            if fav.source == job.get('source') and fav.title == job.get('title') and fav.company == job.get('company'):
                return fav
        return None
    
    def list_all(self) -> List[JobFavorite]:
        """列出所有收藏"""
        return list(self.favorites.values())
    
    def list_by_category(self, category: str) -> List[JobFavorite]:
        """按分类列出收藏"""
        return [f for f in self.favorites.values() if f.category == category]
    
    def list_by_status(self, status: str) -> List[JobFavorite]:
        """按状态列出收藏"""
        return [f for f in self.favorites.values() if f.status == status]
    
    def list_by_priority(self, min_priority: int = 1) -> List[JobFavorite]:
        """按优先级列出收藏"""
        return [f for f in self.favorites.values() if f.priority >= min_priority]
    
    def search(self, keyword: str) -> List[JobFavorite]:
        """搜索收藏"""
        keyword = keyword.lower()
        results = []
        
        for fav in self.favorites.values():
            if (keyword in fav.title.lower() or
                keyword in fav.company.lower() or
                keyword in fav.city.lower() or
                any(keyword in str(t).lower() for t in fav.tags) or
                keyword in fav.notes.lower()):
                results.append(fav)
        
        return results
    
    def get_statistics(self) -> Dict:
        """获取收藏统计"""
        total = len(self.favorites)
        
        by_status = {}
        by_category = {}
        by_source = {}
        total_salary = 0
        salary_count = 0
        
        for fav in self.favorites.values():
            # 按状态统计
            by_status[fav.status] = by_status.get(fav.status, 0) + 1
            
            # 按分类统计
            by_category[fav.category] = by_category.get(fav.category, 0) + 1
            
            # 按来源统计
            by_source[fav.source_name] = by_source.get(fav.source_name, 0) + 1
            
            # 平均薪资
            if fav.salary_offered:
                nums = re.findall(r'\d+', fav.salary_offered)
                if nums:
                    total_salary += int(nums[0]) * 1000
                    salary_count += 1
        
        return {
            "total": total,
            "by_status": by_status,
            "by_category": by_category,
            "by_source": by_source,
            "avg_offer_salary": total_salary // salary_count if salary_count > 0 else 0
        }
    
    def export(self, favorite_ids: List[str] = None, format: str = "json") -> str:
        """
        导出收藏
        
        Args:
            favorite_ids: 指定ID列表，None表示全部
            format: 导出格式 (json/csv)
        
        Returns:
            导出内容
        """
        if favorite_ids:
            favorites = [self.favorites[fid] for fid in favorite_ids if fid in self.favorites]
        else:
            favorites = list(self.favorites.values())
        
        if format == "json":
            return json.dumps([f.to_dict() for f in favorites], ensure_ascii=False, indent=2)
        elif format == "csv":
            return self._export_csv(favorites)
        
        return ""
    
    def _export_csv(self, favorites: List[JobFavorite]) -> str:
        """导出为CSV"""
        lines = ["序号,职位名称,公司,薪资,城市,区域,来源,状态,分类,优先级,申请时间,备注"]
        
        for i, fav in enumerate(favorites, 1):
            line = f'{i},"{fav.title}","{fav.company}","{fav.salary}","{fav.city}","{fav.district}","{fav.source_name}","{fav.status}","{fav.category}",{fav.priority},"{fav.application_date}","{fav.notes}"'
            lines.append(line)
        
        return "\n".join(lines)
    
    def import_from_jobs(self, jobs: List[Dict], category: str = "意向岗位") -> int:
        """
        批量导入职位到收藏
        
        Args:
            jobs: 职位列表
            category: 分类
        
        Returns:
            成功导入数量
        """
        count = 0
        for job in jobs:
            if not self.find_by_job(job):
                self.add(job, category)
                count += 1
        
        return count


# 便捷函数
def add_favorite(job: Dict, category: str = "意向岗位", notes: str = "", priority: int = 3) -> JobFavorite:
    """添加收藏"""
    manager = FavoritesManager()
    return manager.add(job, category, notes, priority)


def remove_favorite(favorite_id: str) -> bool:
    """移除收藏"""
    manager = FavoritesManager()
    return manager.remove(favorite_id)


def list_favorites(category: str = None) -> List[JobFavorite]:
    """列出收藏"""
    manager = FavoritesManager()
    if category:
        return manager.list_by_category(category)
    return manager.list_all()


def update_favorite(favorite_id: str, updates: Dict = None, **kwargs) -> Optional[JobFavorite]:
    """更新收藏"""
    manager = FavoritesManager()
    return manager.update(favorite_id, updates or kwargs)


def get_favorite_stats() -> Dict:
    """获取统计"""
    manager = FavoritesManager()
    return manager.get_statistics()


if __name__ == "__main__":
    # 测试
    manager = FavoritesManager()
    
    # 模拟职位数据
    test_job = {
        "title": "高级后端开发工程师",
        "company": "字节跳动",
        "salary": "35k-60k",
        "city": "北京",
        "district": "海淀区",
        "source": "zhaopin",
        "sourceName": "智联招聘",
        "url": "https://www.zhaopin.com/jobdetail/example.htm",
        "experience": "3-5年",
        "education": "本科",
        "tags": ["五险一金", "股票期权", "免费三餐"],
        "relevanceScore": 0.92
    }
    
    # 添加收藏
    fav = manager.add(test_job, category="意向岗位", notes="很想去！", priority=5)
    print(f"✅ 已收藏: {fav.title} @ {fav.company}")
    
    # 列出收藏
    print(f"\n📋 收藏总数: {len(manager.list_all())}")
    
    # 按分类列出
    for cat in manager.categories:
        favs = manager.list_by_category(cat["name"])
        if favs:
            print(f"  {cat['emoji']} {cat['name']}: {len(favs)}")
    
    # 搜索
    results = manager.search("字节")
    print(f"\n🔍 搜索'字节': {len(results)}个结果")
    
    # 统计
    stats = manager.get_statistics()
    print(f"\n📊 统计: {stats['total']}个收藏")
    print(f"   意向岗位: {stats['by_category'].get('意向岗位', 0)}")
    print(f"   面试中: {stats['by_status'].get('interviewing', 0)}")