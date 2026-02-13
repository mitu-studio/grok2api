# 视频 URL 处理机制

## 概述

视频生成完成后，API 会返回视频和缩略图的 URL。URL 的格式取决于 `app.app_url` 配置。

## URL 处理方式

### 方式 1：通过服务器代理（推荐）

**配置：** 设置 `app.app_url` 为你的服务器地址

```toml
[app]
app_url = "http://your-server:8000"
```

**返回的 URL 格式：**
```
http://your-server:8000/v1/files/video/users/xxx/generated/xxx/generated_video.mp4
http://your-server:8000/v1/files/image/users/xxx/generated/xxx/thumbnail.jpg
```

**优点：**
- 统一的访问入口
- 可以添加访问控制
- 支持缓存管理
- 避免跨域问题

**工作原理：**
1. 视频生成完成后，服务器自动下载视频到本地缓存
2. 返回指向服务器的 URL
3. 客户端通过 `/v1/files/video/...` 访问视频
4. 服务器从缓存返回视频内容

### 方式 2：直接访问 Grok CDN

**配置：** 不设置 `app_url` 或设置为空

```toml
[app]
app_url = ""
```

**返回的 URL 格式：**
```
https://assets.grok.com/users/xxx/generated/xxx/generated_video.mp4
https://assets.grok.com/users/xxx/generated/xxx/thumbnail.jpg
```

**优点：**
- 直接访问，速度快
- 不占用服务器带宽
- 不需要本地存储

**缺点：**
- 可能有跨域限制
- 无法添加访问控制
- URL 可能有时效性

## 配置建议

### 开发环境

```toml
[app]
app_url = "http://localhost:8000"
```

### 生产环境（有域名）

```toml
[app]
app_url = "https://your-domain.com"
```

### 生产环境（无域名/直接访问 CDN）

```toml
[app]
app_url = ""
```

## 缓存管理

当使用服务器代理模式时，视频会被缓存到本地。

### 查看缓存

访问管理面板：`http://your-server:8000/admin` → 缓存管理

### 清理缓存

可以通过管理面板手动清理，或配置自动清理：

```toml
[cache]
enable_auto_clean = true
limit_mb = 1024  # 缓存上限 1GB
```

## 示例

### Python 客户端

```python
import requests

# 创建任务
response = requests.post(
    "http://localhost:8000/v1/videos",
    headers={
        "Authorization": "Bearer YOUR_API_KEY",
        "Content-Type": "application/json"
    },
    json={
        "model": "grok-imagine-1.0-video",
        "prompt": "一只可爱的猫咪"
    }
)

task_id = response.json()["id"]

# 轮询直到完成
while True:
    response = requests.get(
        f"http://localhost:8000/v1/videos/{task_id}",
        headers={"Authorization": "Bearer YOUR_API_KEY"}
    )
    
    task = response.json()
    if task["status"] == "completed":
        video_url = task["video_url"]
        print(f"视频 URL: {video_url}")
        
        # 下载视频
        video_response = requests.get(video_url)
        with open("video.mp4", "wb") as f:
            f.write(video_response.content)
        break
    
    time.sleep(2)
```

### JavaScript 客户端

```javascript
// 创建任务
const createResponse = await fetch("http://localhost:8000/v1/videos", {
  method: "POST",
  headers: {
    "Authorization": "Bearer YOUR_API_KEY",
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    model: "grok-imagine-1.0-video",
    prompt: "一只可爱的猫咪"
  })
});

const { id: taskId } = await createResponse.json();

// 轮询直到完成
while (true) {
  const statusResponse = await fetch(
    `http://localhost:8000/v1/videos/${taskId}`,
    {
      headers: { "Authorization": "Bearer YOUR_API_KEY" }
    }
  );
  
  const task = await statusResponse.json();
  
  if (task.status === "completed") {
    console.log("视频 URL:", task.video_url);
    
    // 在网页中显示视频
    const video = document.createElement("video");
    video.src = task.video_url;
    video.controls = true;
    document.body.appendChild(video);
    break;
  }
  
  await new Promise(resolve => setTimeout(resolve, 2000));
}
```

## 故障排查

### 问题 1：视频 URL 无法访问

**可能原因：**
- `app_url` 配置不正确
- 服务器未启动或端口被占用
- 防火墙阻止访问

**解决方案：**
1. 检查 `app_url` 配置是否正确
2. 确保服务器正常运行
3. 检查防火墙设置

### 问题 2：视频下载很慢

**可能原因：**
- 使用服务器代理模式，服务器带宽不足
- 缓存未命中，需要重新下载

**解决方案：**
1. 考虑使用直接访问 CDN 模式（设置 `app_url = ""`）
2. 增加服务器带宽
3. 使用 CDN 加速

### 问题 3：缓存占用空间过大

**解决方案：**
1. 启用自动清理：`cache.enable_auto_clean = true`
2. 降低缓存上限：`cache.limit_mb = 512`
3. 手动清理缓存（通过管理面板）

## 安全建议

1. **生产环境必须配置 `app_url`**
   - 避免暴露内部 IP
   - 使用 HTTPS 加密传输

2. **启用 API 密钥认证**
   - 设置 `app.api_key`
   - 所有请求必须携带 Authorization 头

3. **限制访问来源**
   - 配置 CORS 白名单
   - 使用反向代理（如 Nginx）

4. **定期清理缓存**
   - 避免磁盘空间耗尽
   - 删除过期的视频文件
