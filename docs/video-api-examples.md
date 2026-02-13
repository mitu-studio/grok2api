# 视频生成 API 使用示例

## API 端点

### 1. 创建视频生成任务

```bash
POST /v1/videos
```

支持两种请求格式：
- **multipart/form-data**：支持文件上传（参考图）
- **application/json**：纯 JSON 请求

**multipart/form-data 请求示例：**

```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "model=grok-imagine-1.0-video" \
  -F "prompt=猫咪听歌摇头晃脑，下大雨" \
  -F "aspect_ratio=2:3" \
  -F "seconds=6" \
  -F "size=720P"
```

**JSON 请求示例：**

```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "grok-imagine-1.0-video",
    "prompt": "猫咪听歌摇头晃脑，下大雨",
    "aspect_ratio": "2:3",
    "seconds": 6,
    "size": "720P"
  }'
```

**带参考图的请求：**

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

**使用预设模型生成 15 秒横屏视频：**

```bash
curl -X POST http://localhost:8000/v1/videos \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "model=grok-imagine-1.0-video-landscape-15s" \
  -F "prompt=海浪拍打沙滩，夕阳西下" \
  -F "size=1080P"
```

**响应示例：**

```json
{
  "id": "grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227",
  "object": "video.generation",
  "model": "grok-imagine-1.0-video",
  "status": "queued",
  "progress": 0,
  "created_at": 1770647276,
  "size": "720P"
}
```

### 2. 查询任务状态

```bash
GET /v1/videos/{task_id}
```

**请求示例：**

```bash
curl -X GET http://localhost:8000/v1/videos/grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

**响应示例（处理中）：**

```json
{
  "id": "grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227",
  "object": "video.generation",
  "model": "grok-imagine-1.0-video",
  "status": "processing",
  "progress": 45,
  "created_at": 1770647276,
  "size": "720P"
}
```

**响应示例（完成）：**

```json
{
  "id": "grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227",
  "object": "video.generation",
  "model": "grok-imagine-1.0-video",
  "status": "completed",
  "progress": 100,
  "created_at": 1770647276,
  "size": "720P",
  "video_url": "http://your-server:8000/v1/files/video/users/xxx/generated/xxx/generated_video.mp4",
  "thumbnail_url": "http://your-server:8000/v1/files/image/users/xxx/generated/xxx/thumbnail.jpg"
}
```

**注意：** 
- 如果配置了 `app.app_url`，视频 URL 会通过服务器代理访问
- 如果未配置，则返回 Grok 原始 URL（`https://assets.grok.com/...`）

**响应示例（失败）：**

```json
{
  "id": "grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227",
  "object": "video.generation",
  "model": "grok-imagine-1.0-video",
  "status": "failed",
  "progress": 30,
  "created_at": 1770647276,
  "size": "720P",
  "error": "Upstream connection failed"
}
```

### 3. 取消任务

```bash
DELETE /v1/videos/{task_id}
```

**请求示例：**

```bash
curl -X DELETE http://localhost:8000/v1/videos/grok:4eb2e2dd-dfa4-4821-ad53-df7dd1762227 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## 参数说明

### model
- `grok-imagine-1.0-video`: 基础视频生成（默认 3:2, 6s）
- `grok-imagine-1.0-video-portrait-6s`: 竖屏 6 秒视频（9:16）
- `grok-imagine-1.0-video-portrait-10s`: 竖屏 10 秒视频（9:16）
- `grok-imagine-1.0-video-portrait-12s`: 竖屏 12 秒视频（9:16）
- `grok-imagine-1.0-video-portrait-15s`: 竖屏 15 秒视频（9:16）
- `grok-imagine-1.0-video-landscape-6s`: 横屏 6 秒视频（16:9）
- `grok-imagine-1.0-video-landscape-10s`: 横屏 10 秒视频（16:9）
- `grok-imagine-1.0-video-landscape-12s`: 横屏 12 秒视频（16:9）
- `grok-imagine-1.0-video-landscape-15s`: 横屏 15 秒视频（16:9）

**注意：** 可以使用基础模型 `grok-imagine-1.0-video` 配合参数自定义，或直接使用预设模型。

### aspect_ratio
- `2:3`: 竖屏
- `3:2`: 横屏
- `1:1`: 方形
- `9:16`: 手机竖屏
- `16:9`: 宽屏

### seconds
- `6`: 6 秒
- `10`: 10 秒
- `12`: 12 秒
- `15`: 15 秒

**提示：** 使用预设模型（如 `grok-imagine-1.0-video-landscape-15s`）时，seconds 参数会被忽略。

### size
- `720P`: 标清（内部映射为 480p）
- `1080P`: 高清（内部映射为 720p）

## 状态码说明

- `queued`: 任务已创建，等待处理
- `processing`: 正在生成视频
- `completed`: 生成完成
- `failed`: 生成失败
- `cancelled`: 已取消

## Python 客户端示例

```python
import requests
import time

API_BASE = "http://localhost:8000/v1"
API_KEY = "YOUR_API_KEY"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# 1. 创建任务（JSON 格式）
response = requests.post(
    f"{API_BASE}/videos",
    headers=headers,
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

# 2. 轮询任务状态
while True:
    response = requests.get(
        f"{API_BASE}/videos/{task_id}",
        headers=headers
    )
    
    task = response.json()
    status = task["status"]
    progress = task["progress"]
    
    print(f"状态: {status}, 进度: {progress}%")
    
    if status == "completed":
        print(f"视频生成完成: {task['video_url']}")
        break
    elif status == "failed":
        print(f"生成失败: {task.get('error', 'Unknown error')}")
        break
    elif status == "cancelled":
        print("任务已取消")
        break
    
    time.sleep(2)  # 每 2 秒查询一次
```

## JavaScript 客户端示例

```javascript
const API_BASE = "http://localhost:8000/v1";
const API_KEY = "YOUR_API_KEY";

async function generateVideo() {
  // 1. 创建任务（JSON 格式）
  const createResponse = await fetch(`${API_BASE}/videos`, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${API_KEY}`,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: "grok-imagine-1.0-video",
      prompt: "猫咪听歌摇头晃脑，下大雨",
      aspect_ratio: "2:3",
      seconds: 6,
      size: "720P"
    })
  });
  
  const task = await createResponse.json();
  const taskId = task.id;
  console.log(`任务已创建: ${taskId}`);
  
  // 2. 轮询任务状态
  while (true) {
    const statusResponse = await fetch(`${API_BASE}/videos/${taskId}`, {
      headers: {
        "Authorization": `Bearer ${API_KEY}`
      }
    });
    
    const taskStatus = await statusResponse.json();
    console.log(`状态: ${taskStatus.status}, 进度: ${taskStatus.progress}%`);
    
    if taskStatus.status === "completed") {
      console.log(`视频生成完成: ${taskStatus.video_url}`);
      if (taskStatus.thumbnail_url) {
        console.log(`缩略图: ${taskStatus.thumbnail_url}`);
      }
      return taskStatus.video_url;
    } else if (taskStatus.status === "failed") {
      throw new Error(`生成失败: ${taskStatus.error}`);
    } else if (taskStatus.status === "cancelled") {
      throw new Error("任务已取消");
    }
    
    await new Promise(resolve => setTimeout(resolve, 2000)); // 每 2 秒查询一次
  }
}

generateVideo().then(url => {
  console.log("视频 URL:", url);
}).catch(err => {
  console.error("错误:", err);
});
```

## 注意事项

1. 任务 ID 格式为 `grok:uuid`
2. 建议轮询间隔为 2-5 秒
3. 视频生成通常需要 30-120 秒
4. 任务数据存储在内存中，服务重启后会丢失（生产环境建议使用 Redis）
5. 完成的任务会保留在内存中，可以重复查询
6. 可以使用基础模型 `grok-imagine-1.0-video` 配合参数自定义，或直接使用预设模型（如 `grok-imagine-1.0-video-landscape-15s`）
7. 预设模型已包含比例和时长信息，无需额外指定 aspect_ratio 和 seconds 参数
