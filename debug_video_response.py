"""
调试视频生成响应数据
用于查看 Grok API 返回的完整响应结构
"""

import asyncio
import orjson
from app.services.grok.services.media import VideoService
from app.services.token import get_token_manager
from app.services.grok.models.model import ModelService
from app.core.config import config


async def debug_video_generation():
    """调试视频生成"""
    # 加载配置
    await config.load()
    
    # 获取 token
    token_mgr = await get_token_manager()
    await token_mgr.reload_if_stale()
    
    model = "grok-imagine-1.0-video"
    pool_candidates = ModelService.pool_candidates_for_model(model)
    token_info = token_mgr.get_token_for_video(
        resolution="480p",
        video_length=6,
        pool_candidates=pool_candidates,
    )
    
    if not token_info:
        print("❌ No available tokens")
        return
    
    token = token_info.token
    if token.startswith("sso="):
        token = token[4:]
    
    print(f"✅ Using token: {token[:20]}...")
    
    # 生成视频
    service = VideoService()
    prompt = "一只可爱的猫咪"
    
    print(f"\n🎬 Generating video: {prompt}")
    print(f"   Model: {model}")
    print(f"   Aspect ratio: 3:2")
    print(f"   Length: 6s")
    print(f"   Resolution: 480p")
    print("-" * 80)
    
    response = await service.generate(
        token=token,
        prompt=prompt,
        aspect_ratio="3:2",
        video_length=6,
        resolution_name="480p",
        preset="normal"
    )
    
    # 处理响应
    line_count = 0
    video_url = None
    
    async for line in response:
        if not line:
            continue
        
        line_count += 1
        
        try:
            data = orjson.loads(line)
            resp = data.get("result", {}).get("response", {})
            
            # 打印所有响应键
            if resp:
                print(f"\n📦 Response #{line_count} keys: {list(resp.keys())}")
            
            # 检查视频生成进度
            if progress_data := resp.get("streamingVideoGenerationResponse"):
                progress = progress_data.get("progress", 0)
                print(f"   📊 Progress: {progress}%")
                print(f"   📋 Progress data keys: {list(progress_data.keys())}")
                
                # 打印完整的进度数据
                if progress == 100:
                    print(f"\n✅ Video generation completed!")
                    print(f"   📄 Full progress data:")
                    print(f"   {orjson.dumps(progress_data, option=orjson.OPT_INDENT_2).decode()}")
                    
                    video_url = progress_data.get("videoUrl", "")
                    if video_url:
                        print(f"\n🎥 Video URL: {video_url}")
                        break
                    else:
                        print(f"\n⚠️  No videoUrl field found!")
                        print(f"   Available fields: {list(progress_data.keys())}")
            
            # 检查其他可能包含视频 URL 的字段
            if mr := resp.get("modelResponse"):
                print(f"   📋 modelResponse keys: {list(mr.keys())}")
                if videos := mr.get("videos"):
                    print(f"   🎥 Found videos field: {videos}")
                    video_url = videos[0].get("url") if videos else None
                    if video_url:
                        print(f"   🎥 Video URL from modelResponse: {video_url}")
                        break
        
        except Exception as e:
            print(f"❌ Error parsing line: {e}")
            print(f"   Raw line: {line[:200]}...")
    
    print("\n" + "=" * 80)
    print(f"📊 Summary:")
    print(f"   Total responses: {line_count}")
    print(f"   Video URL found: {'✅ Yes' if video_url else '❌ No'}")
    if video_url:
        print(f"   URL: {video_url}")


if __name__ == "__main__":
    asyncio.run(debug_video_generation())
