# 视频 API 故障排查指南

## 常见错误

### 1. "Field required" 错误

**错误信息：**
```json
{
  "error": {
    "message": "Field required",
    "type": "invalid_request_error",
    "param": "body.model",
    "code": "missing"
  }
}
```

**原因：** 请求格式不正确或缺少必填字段

**解决方案：**

#### JSON 格式请求（推荐）

确保设置正确的 Content-Type 头：

```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "grok-imagine-1.0-video",
    "prompt": "猫咪听歌摇头晃脑"
  }'
```

**Python 示例：**
```python
import requests

response = requests.post(
    "http://localhost:8000/v1/videos",
    headers={
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"  # 重要！
    },
    json={  # 使用 json 参数，不是 data
        "model": "grok-imagine-1.0-video",
        "prompt": "猫咪听歌摇头晃脑",
        "aspect_ratio": "2:3",
        "seconds": 6,
        "size": "720P"
    }
)
```

#### multipart/form-data 格式请求

用于上传参考图：

```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "model=grok-imagine-1.0-video" \
  -F "prompt=让这张图片动起来" \
  -F "input_reference=@image.jpg"
```

**Python 示例：**
```python
import requests

response = requests.post(
    "http://localhost:8000/v1/videos",
    headers={
        "Authorization": "Bearer YOUR_API_KEY"
        # 不要设置 Content-Type，让 requests 自动处理
    },
    data={  # 使用 data 参数
        "model": "grok-imagine-1.0-video",
        "prompt": "让这张图片动起来"
    },
    files={
        "input_reference": open("image.jpg", "rb")
    }
)
```

### 2. "model is required" 错误

**原因：** 缺少 model 参数

**解决方案：** 确保请求中包含 model 字段

```json
{
  "model": "grok-imagine-1.0-video",  // 必填
  "prompt": "视频描述"                 // 必填
}
```

### 3. "Invalid aspect_ratio" 错误

**原因：** aspect_ratio 参数值不正确

**有效值：**
- `2:3` - 竖屏
- `3:2` - 横屏
- `1:1` - 方形
- `9:16` - 手机竖屏
- `16:9` - 宽屏

### 4. "Invalid video_length" 错误

**原因：** seconds 参数值不正确

**有效值：**
- `6` - 6 秒（grok-video-3）
- `10` - 10 秒（grok-video-pro）
- `12` - 12 秒
- `15` - 15 秒（grok-video-pro）

### 5. "No available tokens" 错误

**原因：** 没有可用的 Token 或所有 Token 都被限流

**解决方案：**
1. 检查 Token 管理面板，确保有可用的 Token
2. 等待限流 Token 恢复
3. 添加更多 Token

### 6. "No video URL in response" 错误

**原因：** 视频生成完成但未能从响应中提取到视频 URL

**可能的原因：**
1. Grok API 响应格式变化
2. 网络问题导致响应不完整
3. Token 权限不足

**调试步骤：**

1. 查看服务器日志，检查是否有详细的错误信息
2. 使用调试脚本查看完整响应：
   ```bash
   python debug_video_response.py
   ```
3. 尝试使用 chat completions 接口测试：
   ```bash
   python test_video_chat.py
   ```
4. 检查 Token 是否有视频生成权限
5. 尝试使用不同的 Token

**临时解决方案：**
使用 `/v1/chat/completions` 接口生成视频：
```python
import requests

response = requests.post(
    "http://localhost:8000/v1/chat/completions",
    headers={
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    },
    json={
        "model": "grok-imagine-1.0-video",
        "messages": [
            {"role": "user", "content": "一只可爱的猫咪"}
        ],
        "stream": False,
        "video_config": {
            "aspect_ratio": "3:2",
            "video_length": 6,
            "resolution_name": "480p"
        }
    }
)
```

## 请求格式对比

### JSON 格式（推荐）

**优点：**
- 语法简洁
- 易于调试
- 支持所有编程语言

**缺点：**
- 不支持文件上传（参考图）

**示例：**
```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "grok-imagine-1.0-video",
    "prompt": "猫咪听歌摇头晃脑",
    "aspect_ratio": "2:3",
    "seconds": 6,
    "size": "720P"
  }'
```

### multipart/form-data 格式

**优点：**
- 支持文件上传（参考图）

**缺点：**
- 语法稍复杂

**示例：**
```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "model=grok-imagine-1.0-video" \
  -F "prompt=让这张图片动起来" \
  -F "aspect_ratio=3:2" \
  -F "seconds=6" \
  -F "size=720P" \
  -F "input_reference=@/path/to/image.jpg"
```

## 完整的工作流程

### 1. 创建任务

```python
import requests
import time

API_BASE = "http://localhost:8000/v1"
API_KEY = "YOUR_API_KEY"

# 创建任务
response = requests.post(
    f"{API_BASE}/videos",
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "grok-imagine-1.0-video",
        "prompt": "猫咪听歌摇头晃脑，下大雨",
        "aspect_ratio": "2:3",
        "seconds": 6,
        "size": "720P"
    }
)

task = response.json()
task_id = task["id"]
print(f"任务已创建: {task_id}")
print(f"状态: {task['status']}")
```

### 2. 轮询任务状态

```python
# 轮询任务状态
while True:
    response = requests.get(
        f"{API_BASE}/videos/{task_id}",
        headers={"Authorization": f"Bearer {API_KEY}"}
    )
    
    task = response.json()
    status = task["status"]
    progress = task["progress"]
    
    print(f"状态: {status}, 进度: {progress}%")
    
    if status == "completed":
        print(f"✅ 视频生成完成!")
        print(f"视频 URL: {task['video_url']}")
        if task.get('thumbnail_url'):
            print(f"缩略图 URL: {task['thumbnail_url']}")
        break
    elif status == "failed":
        print(f"❌ 生成失败: {task.get('error', 'Unknown error')}")
        break
    elif status == "cancelled":
        print("⚠️ 任务已取消")
        break
    
    time.sleep(2)  # 每 2 秒查询一次
```

### 3. 下载视频

```python
import requests

# 下载视频
video_url = task["video_url"]
video_response = requests.get(video_url)

with open("output.mp4", "wb") as f:
    f.write(video_response.content)

print("视频已保存到 output.mp4")
```

## 调试技巧

### 1. 查看完整的错误信息

```python
try:
    response = requests.post(...)
    response.raise_for_status()
except requests.exceptions.HTTPError as e:
    print(f"HTTP 错误: {e}")
    print(f"响应内容: {e.response.text}")
```

### 2. 打印请求详情

```python
import requests

# 启用调试日志
import logging
logging.basicConfig(level=logging.DEBUG)

response = requests.post(...)
```

### 3. 验证 JSON 格式

```python
import json

data = {
    "model": "grok-video-3",
    "prompt": "测试"
}

# 验证 JSON 是否有效
print(json.dumps(data, indent=2))
```

## 性能优化建议

1. **轮询间隔**：建议 2-5 秒，不要太频繁
2. **超时设置**：视频生成通常需要 30-120 秒
3. **并发控制**：避免同时创建过多任务
4. **错误重试**：失败后可以重试，但要有退避策略

## 联系支持

如果问题仍未解决，请提供以下信息：
- 完整的请求示例（隐藏敏感信息）
- 完整的错误响应
- 使用的编程语言和库版本
- API 服务器日志（如果可访问）
