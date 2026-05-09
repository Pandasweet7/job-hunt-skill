# Job Hunter - 全网职位猎手 v2.1

Firecrawl API 驱动的中国求职一站式助手

## 核心功能

| # | 功能 | 说明 |
|---|------|------|
| 1 | 🔍 **职位搜索** | Firecrawl驱动，2大招聘平台真实数据 |
| 2 | 💰 **薪资谈判** | 市场分析 + 谈判策略建议 |
| 3 | 📈 **行业薪资报告** | 各行业/城市/技能薪资分析 |
| 4 | ⭐ **职位收藏夹** | 分类/优先级/进度管理 |

## 支持平台

| 平台 | 状态 | 特点 |
|------|------|------|
| 智联招聘 | ✅ | 数据完整，传统大厂多 |
| 猎聘 | ✅ | 高端职位，薪资信息全 |

搜索优先级：**Firecrawl JSON提取 → Firecrawl Markdown → 直接API**

## 快速开始

### 1. 安装依赖

```bash
pip install requests beautifulsoup4
```

### 2. 配置 Firecrawl API Key

```python
from job_hunter import set_firecrawl_api_key
set_firecrawl_api_key("fc-your-api-key")
```

或设置环境变量：
```bash
export FIRECRAWL_API_KEY="fc-your-api-key"
```

### 3. 搜索职位

```python
from job_hunter import search_all_platforms

result = search_all_platforms(keyword="Python开发", city="北京", limit=10)
for job in result["data"]["list"]:
    print(f"{job['title']} @ {job['company']} | {job['salary']}")
```

### 4. 单平台搜索

```python
from job_hunter import search_specific_platform

result = search_specific_platform("zhaopin", keyword="前端开发", city="上海", limit=5)
```

## 文件结构

```
job-hunter/
├── SKILL.md
├── README.md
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

## 数据存储

所有数据存储在 `~/.job-hunter/` 目录下：

| 子目录 | 内容 |
|--------|------|
| `config/` | Firecrawl API Key 配置 |
| `saved/` | 搜索结果文件 |
| `favorites/` | 收藏夹数据 |
| `subscriptions/` | 订阅配置 |

## 注意事项

- Firecrawl API Key 是搜索真实数据的必要条件
- 猎聘页面较重，可能触发超时降级到markdown模式
- 猎聘详情页通过本地直连模式抓取，可绕过防爬墙
- 智联招聘详情页因严格的 Security Verification WAF 拦截，采取列表页摘要提取
- 搜索流程全面启用 `ThreadPoolExecutor` 并发池，速度极大提升

## 版本历史

- **v2.2** (2026-05-09)：修复 Firecrawl URL 提取正则丢失问题；添加本地 Liepin 详情页抓取绕过 WAF；全面引入多线程并发 (`ThreadPoolExecutor`) 机制提升近 50% 抓取效率；跳过对智联等被拦截平台的无用详情页请求。
- **v2.1** (2026-05-07)：移除BOSS直聘（需登录无法爬取）和模拟数据，修复markdown多行解析，新增猎聘内联字段提取
- **v2.0** (2026-05-02)：集成Firecrawl API，精简为3大有效平台，延迟导入优化启动，去除pandas/geopy依赖，移除失效模块

## 许可

MIT License
