"""
职位订阅和定时推送模块
支持设置订阅、取消订阅、检查更新
"""

import json
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
from common import get_data_dir, load_json_file, save_json_file

logger = logging.getLogger("job-hunter")


def _get_search_all_platforms():
    import importlib, sys
    _scripts_dir = str(Path(__file__).parent)
    if _scripts_dir not in sys.path:
        sys.path.insert(0, _scripts_dir)
    return importlib.import_module("search_jobs").search_all_platforms


SUBSCRIPTION_DIR = get_data_dir("subscriptions")


class SubscriptionManager:
    """订阅管理器"""
    
    def __init__(self):
        self.subscriptions = self._load_subscriptions()
    
    def _get_subscription_file(self) -> Path:
        return SUBSCRIPTION_DIR / "subscriptions.json"
    
    def _load_subscriptions(self) -> List[Dict]:
        return load_json_file(self._get_subscription_file(), 'subscriptions')
    
    def _save_subscriptions(self):
        save_json_file(self._get_subscription_file(), 'subscriptions', self.subscriptions)
    
    def add_subscription(
        self,
        keyword: str,
        city: str,
        user_location: Optional[str] = None,
        frequency: str = "daily",
        push_time: str = "09:00",
        enabled: bool = True
    ) -> Dict:
        """
        添加订阅
        
        Args:
            keyword: 关键词
            city: 城市
            user_location: 用户位置（可选）
            frequency: 推送频率 - daily/weekly/custom
            push_time: 推送时间（HH:MM格式）
            enabled: 是否启用
        
        Returns:
            创建的订阅对象
        """
        # 生成订阅ID
        sub_id = f"{keyword}_{city}_{int(time.time())}"
        
        subscription = {
            "id": sub_id,
            "keyword": keyword,
            "city": city,
            "userLocation": user_location,
            "frequency": frequency,
            "pushTime": push_time,
            "enabled": enabled,
            "createdAt": datetime.now().isoformat(),
            "lastPush": None,
            "lastCount": 0
        }
        
        self.subscriptions.append(subscription)
        self._save_subscriptions()
        
        return subscription
    
    def remove_subscription(self, sub_id: str) -> bool:
        """
        移除订阅
        
        Args:
            sub_id: 订阅ID
        
        Returns:
            是否成功移除
        """
        original_len = len(self.subscriptions)
        self.subscriptions = [s for s in self.subscriptions if s['id'] != sub_id]
        
        if len(self.subscriptions) < original_len:
            self._save_subscriptions()
            return True
        return False
    
    def update_subscription(self, sub_id: str, updates: Dict) -> Optional[Dict]:
        """
        更新订阅
        
        Args:
            sub_id: 订阅ID
            updates: 更新内容
        
        Returns:
            更新后的订阅对象
        """
        for sub in self.subscriptions:
            if sub['id'] == sub_id:
                sub.update(updates)
                self._save_subscriptions()
                return sub
        return None
    
    def get_subscription(self, sub_id: str) -> Optional[Dict]:
        """获取指定订阅"""
        for sub in self.subscriptions:
            if sub['id'] == sub_id:
                return sub
        return None
    
    def list_subscriptions(self, enabled_only: bool = False) -> List[Dict]:
        """
        列出所有订阅
        
        Args:
            enabled_only: 仅显示启用的
        
        Returns:
            订阅列表
        """
        if enabled_only:
            return [s for s in self.subscriptions if s.get('enabled', True)]
        return self.subscriptions
    
    def check_and_push(self) -> List[Dict]:
        """
        检查所有启用的订阅，返回需要推送的新职位
        
        Returns:
            需要推送的职位列表（按订阅分组）
        """
        results = []
        now = datetime.now()
        
        for sub in self.subscriptions:
            if not sub.get('enabled', True):
                continue
            
            # 检查是否到推送时间
            if not self._should_push_now(sub, now):
                continue
            
            # 搜索新职位
            try:
                search_all_platforms = _get_search_all_platforms()
                result = search_all_platforms(
                    keyword=sub['keyword'],
                    city=sub['city'],
                    user_location=sub.get('userLocation'),
                    limit=20
                )
                
                new_jobs = result.get('data', {}).get('list', [])
                
                # 过滤出24小时内发布的新职位
                recent_jobs = self._filter_recent_jobs(new_jobs)
                
                if recent_jobs:
                    results.append({
                        "subscription": sub,
                        "jobs": recent_jobs,
                        "count": len(recent_jobs)
                    })
                    
                    # 更新最后推送时间
                    sub['lastPush'] = now.isoformat()
                    sub['lastCount'] = len(recent_jobs)
                
            except Exception as e:
                logger.error(f"检查订阅 {sub['keyword']} 时出错: {e}")
                continue
        
        if results:
            self._save_subscriptions()
        
        return results
    
    def _should_push_now(self, sub: Dict, now: datetime) -> bool:
        """检查是否应该推送"""
        frequency = sub.get('frequency', 'daily')
        push_time = sub.get('pushTime', '09:00')
        last_push = sub.get('lastPush')
        
        if not last_push:
            return True
        
        last_push_time = datetime.fromisoformat(last_push)
        
        if frequency == 'daily':
            # 每天推送一次
            return (now - last_push_time).days >= 1
        elif frequency == 'weekly':
            # 每周推送一次
            return (now - last_push_time).days >= 7
        elif frequency == 'custom':
            # 自定义时间检查
            push_hour, push_min = map(int, push_time.split(':'))
            if now.hour == push_hour and now.minute <= 5:
                if (now - last_push_time).total_seconds() >= 3600:
                    return True
            return False
        
        return False
    
    def _filter_recent_jobs(self, jobs: List[Dict], hours: int = 24) -> List[Dict]:
        """过滤出最近发布的职位"""
        recent_jobs = []
        now = datetime.now()
        
        for job in jobs:
            publish_date = job.get('publishDate', '')
            if not publish_date:
                # 如果没有日期信息，默认为新职位
                recent_jobs.append(job)
                continue
            
            try:
                # 尝试解析日期
                pub_time = datetime.fromisoformat(publish_date)
                if (now - pub_time).total_seconds() <= hours * 3600:
                    recent_jobs.append(job)
            except Exception:
                # 如果解析失败，默认认为是新职位
                recent_jobs.append(job)
        
        return recent_jobs
    
    def generate_push_message(self, result: Dict) -> str:
        """
        生成推送消息
        
        Args:
            result: check_and_push返回的结果
        
        Returns:
            格式化的推送消息
        """
        sub = result['subscription']
        jobs = result['jobs']
        
        lines = [
            f"🔔 【{sub['keyword']}】职位更新提醒",
            f"📍 城市：{sub['city']}",
            f"📊 新职位：{result['count']}个",
            "",
            "---最新职位---"
        ]
        
        for i, job in enumerate(jobs[:10], 1):
            lines.append(
                f"\n{i}. 【{job['title']}】{job['company']}\n"
                f"   💰 {job['salary']} | 📍 {job['district']}\n"
                f"   🔗 {job['url']}"
            )
        
        if len(jobs) > 10:
            lines.append(f"\n...还有{len(jobs) - 10}个新职位")
        
        lines.append("\n---")
        lines.append("回复「取消订阅」可退订此关键词")
        
        return "\n".join(lines)


def setup_subscription(
    keyword: str,
    city: str,
    user_location: str = None,
    frequency: str = "daily",
    push_time: str = "09:00"
) -> Dict:
    """
    快速设置订阅的便捷函数
    
    Args:
        keyword: 关键词
        city: 城市
        user_location: 用户位置（可选）
        frequency: 推送频率
        push_time: 推送时间
    
    Returns:
        订阅对象
    """
    manager = SubscriptionManager()
    return manager.add_subscription(
        keyword=keyword,
        city=city,
        user_location=user_location,
        frequency=frequency,
        push_time=push_time
    )


def cancel_subscription(sub_id: str) -> bool:
    """取消订阅的便捷函数"""
    manager = SubscriptionManager()
    return manager.remove_subscription(sub_id)


def list_all_subscriptions() -> List[Dict]:
    """列出所有订阅的便捷函数"""
    manager = SubscriptionManager()
    return manager.list_subscriptions()


if __name__ == "__main__":
    # 测试订阅功能
    manager = SubscriptionManager()
    
    # 添加测试订阅
    sub = manager.add_subscription(
        keyword="Python开发",
        city="北京",
        frequency="daily",
        push_time="09:00"
    )
    print("创建订阅:", sub['id'])
    
    # 列出订阅
    print("\n当前订阅:")
    for s in manager.list_subscriptions():
        print(f"  - {s['keyword']} @ {s['city']} ({s['frequency']})")
    
    # 检查并推送
    print("\n检查更新...")
    results = manager.check_and_push()
    for result in results:
        print(manager.generate_push_message(result))
    
    # 取消订阅
    # manager.remove_subscription(sub['id'])