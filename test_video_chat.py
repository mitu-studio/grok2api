"""
通过 chat completions 接口测试视频生成
这个接口已经在项目中正常工作
"""

import requests
import json

API_BASE = "http://localhost:8000/v1"
API_KEY = "your-api-key"  # 替换为你的 API Key

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# 使用 chat completions 接口生成视频
print("测试: 通过 chat completions 接口生成视频")
print("-" * 50)

data = {
    "model": "grok-imagine-1.0-video",
    "messages": [
        {"role": "user", "content": "一只可爱的猫咪在玩耍"}
    ],
    "stream": False,
    "video_config": {
        "aspect_ratio": "3:2",
        "video_length": 6,
        "resolution_name": "480p",
        "preset": "normal"
    }
}

try:
    response = requests.post(
        f"{API_BASE}/chat/completions",
        headers=headers,
        json=data
    )
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        # 提取视频 URL
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        print(f"\n内容: {content}")
        
        # 检查是否包含视频标签或 URL
        if "video" in content.lower() or "http" in content:
            print("\n✅ 视频生成成功！")
        else:
            print("\n⚠️  响应中未找到视频内容")
    else:
        print(f"错误响应: {response.text}")
        
except Exception as e:
    print(f"错误: {e}")
