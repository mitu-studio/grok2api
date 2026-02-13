"""
完整的视频生成示例
包含创建任务、轮询状态、下载视频
"""

import requests
import time
import os

API_BASE = "http://localhost:8000/v1"
API_KEY = "your-api-key"  # 替换为你的 API Key

def create_video_task(prompt: str, model: str = "grok-imagine-1.0-video"):
    """创建视频生成任务"""
    print(f"🎬 创建视频任务...")
    print(f"   提示词: {prompt}")
    print(f"   模型: {model}")
    
    response = requests.post(
        f"{API_BASE}/videos",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": model,
            "prompt": prompt,
            "aspect_ratio": "16:9",
            "seconds": 6,
            "size": "720P"
        }
    )
    
    if response.status_code != 200:
        print(f"❌ 创建任务失败: {response.text}")
        return None
    
    task = response.json()
    print(f"✅ 任务已创建: {task['id']}")
    return task['id']


def poll_task_status(task_id: str, interval: int = 2, timeout: int = 300):
    """轮询任务状态"""
    print(f"\n📊 开始轮询任务状态...")
    start_time = time.time()
    
    while True:
        # 检查超时
        if time.time() - start_time > timeout:
            print(f"⏰ 超时 ({timeout}s)")
            return None
        
        # 查询状态
        response = requests.get(
            f"{API_BASE}/videos/{task_id}",
            headers={"Authorization": f"Bearer {API_KEY}"}
        )
        
        if response.status_code != 200:
            print(f"❌ 查询失败: {response.text}")
            return None
        
        task = response.json()
        status = task["status"]
        progress = task["progress"]
        
        # 显示进度
        elapsed = int(time.time() - start_time)
        print(f"   [{elapsed}s] 状态: {status}, 进度: {progress}%")
        
        # 检查完成状态
        if status == "completed":
            print(f"\n✅ 视频生成完成!")
            print(f"   视频 URL: {task['video_url']}")
            if task.get('thumbnail_url'):
                print(f"   缩略图 URL: {task['thumbnail_url']}")
            return task
        elif status == "failed":
            print(f"\n❌ 生成失败: {task.get('error', 'Unknown error')}")
            return None
        elif status == "cancelled":
            print(f"\n⚠️  任务已取消")
            return None
        
        # 等待下次轮询
        time.sleep(interval)


def download_video(video_url: str, output_path: str = "output.mp4"):
    """下载视频"""
    print(f"\n⬇️  下载视频...")
    print(f"   URL: {video_url}")
    print(f"   保存到: {output_path}")
    
    try:
        response = requests.get(video_url, stream=True)
        response.raise_for_status()
        
        # 获取文件大小
        total_size = int(response.headers.get('content-length', 0))
        
        # 下载文件
        downloaded = 0
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"   进度: {percent:.1f}%", end='\r')
        
        print(f"\n✅ 视频已保存到: {output_path}")
        print(f"   文件大小: {os.path.getsize(output_path) / 1024 / 1024:.2f} MB")
        return True
    except Exception as e:
        print(f"\n❌ 下载失败: {e}")
        return False


def main():
    """主函数"""
    print("=" * 80)
    print("视频生成完整示例")
    print("=" * 80)
    
    # 1. 创建任务
    prompt = "一只可爱的猫咪在阳光下玩耍"
    task_id = create_video_task(prompt)
    
    if not task_id:
        return
    
    # 2. 轮询状态
    task = poll_task_status(task_id)
    
    if not task:
        return
    
    # 3. 下载视频
    video_url = task['video_url']
    download_video(video_url, "generated_video.mp4")
    
    # 4. 下载缩略图（如果有）
    if task.get('thumbnail_url'):
        download_video(task['thumbnail_url'], "thumbnail.jpg")
    
    print("\n" + "=" * 80)
    print("✅ 完成!")
    print("=" * 80)


if __name__ == "__main__":
    main()
