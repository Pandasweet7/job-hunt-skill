import sys
import os
import json
import logging

logging.basicConfig(level=logging.INFO)

# Set up paths
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'scripts')))

from firecrawl_search import firecrawl_scrape_jobs

api_key = "YOUR_API_KEY"

for platform in ["zhaopin", "liepin"]:
    print(f"\n--- Testing {platform} ---")
    try:
        jobs = firecrawl_scrape_jobs(platform, "软件工程师", "北京", api_key=api_key)
        for i, job in enumerate(jobs[:3]):
            print(f"[{i}] {job.get('title')} @ {job.get('company')}")
            print(f"URL: {job.get('url')}")
    except Exception as e:
        print(f"Error testing {platform}: {e}")
