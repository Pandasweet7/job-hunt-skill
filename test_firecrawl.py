import sys
import os
import json
import logging
import requests

logging.basicConfig(level=logging.INFO)

api_key = "YOUR_API_KEY"

url = "https://sou.zhaopin.com/?jl=530&kw=%E8%BD%AF%E4%BB%B6%E5%B7%A5%E7%A8%8B%E5%B8%88"
payload = {
    "url": url,
    "formats": ["json", "markdown"],
    "jsonOptions": {
        "schema": {
            "type": "object",
            "properties": {
                "jobs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "job_title": {"type": "string"},
                            "company_name": {"type": "string"},
                            "url": {"type": "string"}
                        }
                    }
                }
            }
        },
        "prompt": "Extract job listings. Include job title, company name, and the FULL detail page URL (complete https URL)."
    },
    "waitFor": 8000,
}

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {api_key}"
}

print("Sending request to Firecrawl for Zhaopin...")
response = requests.post("https://api.firecrawl.dev/v1/scrape", json=payload, headers=headers)
print("Status Code:", response.status_code)
data = response.json()
print("Extracted JSON:", json.dumps(data.get("data", {}).get("json", {}), indent=2, ensure_ascii=False))

markdown = data.get("data", {}).get("markdown", "")
print("Markdown snippet:")
print(markdown[:1000] if markdown else "None")
