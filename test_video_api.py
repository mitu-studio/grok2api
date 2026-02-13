"""
测试视频生成 API
"""

import requests
import json

API_BASE = "http://localhost:8000/v1"
API_KEY = "your-api-key"  # 替换为你的 API Key

headers = {
    "Authorization": f"Bearer {API_KEY}",
}

# 测试 1: JSON 格式请求
print("测试 1: JSON 格式请求")
print("-" * 50)

json_headers = headers.copy()
json_headers["Content-Type"] = "application/json"

json_data = {
    "model": "grok-imagine-1.0-video",
    "prompt": "猫咪听歌摇头晃脑，下大雨",
    "aspect_ratio": "2:3",
    "seconds": 6,
    "size": "720P"
}

try:
    response = requests.post(
        f"{API_BASE}/videos",
        headers=json_headers,
        json=json_data
    )
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {e}")
    if hasattr(e, 'response'):
        print(f"响应内容: {e.response.text}")

print("\n")

# 测试 2: multipart/form-data 格式请求
print("测试 2: multipart/form-data 格式请求")
print("-" * 50)

form_data = {
    "model": "grok-imagine-1.0-video",
    "prompt": "海浪拍打沙滩",
    "aspect_ratio": "16:9",
    "seconds": "6",
    "size": "720P"
}

try:
    response = requests.post(
        f"{API_BASE}/videos",
        headers=headers,
        data=form_data
    )
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {e}")
    if hasattr(e, 'response'):
        print(f"响应内容: {e.response.text}")

print("\n")

# 测试 3: 查询任务状态（使用测试 1 的任务 ID）
print("测试 3: 查询任务状态")
print("-" * 50)
print("请手动替换 task_id 后运行此部分")

# task_id = "grok:xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
# try:
#     response = requests.get(
#         f"{API_BASE}/videos/{task_id}",
#         headers=headers
#     )
#     print(f"状态码: {response.status_code}")
#     print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
# except Exception as e:
#     print(f"错误: {e}")
