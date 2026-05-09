---
name: job-hunter
description: "中国求职神器 - Firecrawl驱动，整合智联招聘/猎聘2大平台，提供职位搜索/薪资谈判/行业薪资报告/收藏夹的四大功能"
metadata:
  openclaw:
    emoji: "💼"
---

# Job Hunter - 全网职位猎手 v2.1

## 技能定位

中国求职者的**终极一站式助手**，Firecrawl API 驱动，从职位搜索到薪资谈判全覆盖。

## 触发场景速查表

| 功能 | 示例 |
|------|------|
| 🔍 **职位搜索** | "帮我找北京Java开发，15k-30k" |
| 💰 **薪资谈判** | "这个职位应该怎么谈薪资" |
| 📈 **行业薪资** | "给我一份互联网行业薪资报告" |
| ⭐ **职位收藏** | "收藏这个职位" |

---

## 数据来源（2大平台，Firecrawl驱动）

| 平台 | 标识 | 特点 | 状态 |
|------|------|------|------|
| 智联招聘 | `zhaopin` | 传统大厂多，数据完整 | ✅ 可用 |
| 猎聘 | `liepin` | 高端职位，薪资信息全 | ✅ 可用 |

搜索优先级：**Firecrawl JSON提取 → Firecrawl Markdown → 直接API**

---

## 快速开始

### 1. 配置 Firecrawl API Key（首次使用）

```python
from job_hunter import set_firecrawl_api_key
set_firecrawl_api_key("fc-your-api-key")
```

或设置环境变量：
```bash
export FIRECRAWL_API_KEY="fc-your-api-key"
```

### 2. 搜索职位

```python
from job_hunter import search_all_platforms

result = search_all_platforms(
    keyword="后端开发",
    city="北京",
    salary_range=(20000, 50000),
    experience="3-5年",
    education="本科",
    sort_by="salary",
    limit=10
)

for job in result["data"]["list"]:
    print(f"{job['title']} @ {job['company']} | {job['salary']}")
```

---

## 功能概览

| 功能 | 函数 | 说明 |
|------|------|------|
| 职位搜索 | `search_all_platforms()` | 2平台聚合，Firecrawl驱动 |
| 单平台搜索 | `search_specific_platform()` | 指定平台深入搜索 |
| 排序筛选 | `sort_jobs()`, `filter_jobs()` | 按薪资/距离/贴合度排序 |
| 薪资谈判 | `SalaryNegotiationAdvisor` | 市场分析+谈判策略 |
| 行业薪资 | `generate_salary_report()` | 各行业/城市/技能薪资分析 |
| 职位收藏 | `add_favorite()`, `list_favorites()` | 分类/优先级/进度管理 |

---

## 文件结构

```
job-hunter/
├── SKILL.md
├── requirements.txt           # 核心依赖（仅2个）
├── run.py                     # 虚拟环境启动器
├── scripts/
│   ├── __init__.py            # 延迟导入入口
│   ├── search_jobs.py         # 职位搜索
│   ├── firecrawl_search.py    # Firecrawl API 搜索
│   ├── sort_jobs.py           # 排序算法（Haversine距离）
│   ├── save_jobs.py           # 文件保存（CSV/JSON/Excel）
│   ├── format_output.py       # 格式化输出
│   ├── subscription.py        # 定时推送
│   ├── salary_negotiator.py   # 薪资谈判
│   ├── salary_report.py       # 行业薪资报告
│   └── favorites.py           # 职位收藏
```

---

## 依赖安装

```bash
pip install -r requirements.txt
# 仅需：requests, beautifulsoup4
```

## 数据存储

所有数据存储在 `~/.job-hunter/` 目录下：

| 子目录 | 内容 |
|--------|------|
| `config/` | Firecrawl API Key 配置 |
| `saved/` | 搜索结果文件 |
| `favorites/` | 收藏夹数据 |
| `subscriptions/` | 订阅配置 |

---

## 注意事项

- Firecrawl API Key 是搜索真实数据的必要条件
- 猎聘页面较重，可能触发超时降级到markdown模式
- 猎聘详情页通过本地直连模式抓取，可绕过防爬墙
- 智联招聘详情页因严格的 Security Verification WAF 拦截，采取列表页摘要提取
- 搜索流程全面启用 `ThreadPoolExecutor` 并发池，速度极大提升

## 版本历史

- **v2.2** (2026-05-09)：修复 Firecrawl URL 提取正则丢失问题；添加本地 Liepin 详情页抓取绕过 WAF；全面引入多线程并发 (`ThreadPoolExecutor`) 机制提升近 50% 抓取效率；跳过对智联等被拦截平台的无用详情页请求。
- **v2.1** (2026-05-07)：移除BOSS直聘（需登录无法爬取）和模拟数据，修复markdown多行解析，新增猎聘内联字段提取
- **v2.0** (2026-05-02)：集成Firecrawl API，精简为3大有效平台，延迟导入优化启动，移除失效模块
