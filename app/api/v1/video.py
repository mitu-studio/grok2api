"""
Video Generation API 路由 - 异步任务模式
"""

import asyncio
import time
import uuid
from typing import Optional, Union

from fastapi import APIRouter, File, Form, UploadFile, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.logger import logger
from app.core.exceptions import ValidationException, AppException
from app.services.grok.models.model import ModelService
from app.services.grok.services.media import VideoService
from app.services.grok.services.assets import UploadService
from app.services.token import get_token_manager


router = APIRouter(tags=["Video"])


# 任务存储（生产环境建议使用 Redis）
_VIDEO_TASKS = {}


class VideoTask:
    """视频生成任务"""

    def __init__(self, task_id: str, model: str, prompt: str):
        self.id = task_id
        self.object = "video.generation"
        self.model = model
        self.prompt = prompt
        self.status = "queued"  # queued, processing, completed, failed, cancelled
        self.progress = 0
        self.created_at = int(time.time())
        self.size = None
        self.video_url = None
        self.thumbnail_url = None
        self.error = None
        self.aspect_ratio = None
        self.video_length = None

    def to_dict(self):
        """转换为字典"""
        result = {
            "id": self.id,
            "object": self.object,
            "model": self.model,
            "status": self.status,
            "progress": self.progress,
            "created_at": self.created_at,
        }
        if self.size:
            result["size"] = self.size
        if self.video_url:
            result["video_url"] = self.video_url
        if self.thumbnail_url:
            result["thumbnail_url"] = self.thumbnail_url
        if self.error:
            result["error"] = self.error
        return result


class VideoGenerationRequest(BaseModel):
    """视频生成请求（JSON 格式）"""

    model: str = Field(..., description="模型名称")
    prompt: str = Field(..., description="提示词")
    aspect_ratio: Optional[str] = Field("3:2", description="尺寸: 2:3, 3:2, 1:1, 9:16, 16:9")
    seconds: Optional[int] = Field(6, description="视频时长(秒): 6, 10, 12, 15")
    size: Optional[str] = Field("720P", description="分辨率: 720P, 1080P")


def _validate_video_params(
    model: str, aspect_ratio: str, seconds: int, size: str
) -> tuple[str, int, str]:
    """验证并标准化视频参数"""
    # 验证模型
    if not ModelService.valid(model):
        raise ValidationException(
            message=f"The model `{model}` does not exist or you do not have access to it.",
            param="model",
            code="model_not_found",
        )

    model_info = ModelService.get(model)
    if not model_info or not model_info.is_video:
        raise ValidationException(
            message=f"Model `{model}` is not a video generation model.",
            param="model",
            code="invalid_model_type",
        )

    # 验证 aspect_ratio
    allowed_ratios = ["2:3", "3:2", "1:1", "9:16", "16:9"]
    if aspect_ratio not in allowed_ratios:
        raise ValidationException(
            message=f"aspect_ratio must be one of {allowed_ratios}",
            param="aspect_ratio",
            code="invalid_aspect_ratio",
        )

    # 验证 seconds
    if seconds not in (6, 10, 12, 15):
        raise ValidationException(
            message="seconds must be 6, 10, 12, or 15",
            param="seconds",
            code="invalid_video_length",
        )

    # 标准化 size
    size_upper = size.upper()
    if size_upper not in ("720P", "1080P"):
        raise ValidationException(
            message="size must be 720P or 1080P",
            param="size",
            code="invalid_resolution",
        )

    # 转换为内部格式
    resolution_name = "480p" if size_upper == "720P" else "720p"

    return aspect_ratio, seconds, resolution_name


async def _process_video_task(
    task_id: str,
    token: str,
    prompt: str,
    aspect_ratio: str,
    video_length: int,
    resolution_name: str,
    preset: str,
    image_url: Optional[str] = None,
):
    """后台处理视频生成任务"""
    task = _VIDEO_TASKS.get(task_id)
    if not task:
        return

    try:
        task.status = "processing"
        task.progress = 10

        service = VideoService()

        # 生成视频
        if image_url:
            response = await service.generate_from_image(
                token, prompt, image_url, aspect_ratio, video_length, resolution_name, preset
            )
        else:
            response = await service.generate(
                token, prompt, aspect_ratio, video_length, resolution_name, preset
            )

        # 导入 BaseProcessor 用于 URL 处理
        from app.services.grok.processors.base import BaseProcessor
        processor = BaseProcessor(model=task.model, token=token)

        # 处理响应流
        video_url = None
        thumbnail_url = None
        last_response_data = None  # 保存最后一条响应数据用于调试
        
        try:
            async for line in response:
                if not line:
                    continue

                try:
                    import orjson
                    data = orjson.loads(line)
                    resp = data.get("result", {}).get("response", {})
                    last_response_data = resp  # 保存最后一条响应

                    # 更新进度
                    if progress_data := resp.get("streamingVideoGenerationResponse"):
                        progress = progress_data.get("progress", 0)
                        task.progress = min(90, 10 + int(progress * 0.8))
                        
                        logger.debug(f"Video progress: {progress}%, task_id={task_id}")
                        
                        # 当进度达到 100% 时获取视频 URL
                        if progress == 100:
                            raw_video_url = progress_data.get("videoUrl", "")
                            raw_thumbnail_url = progress_data.get("thumbnailImageUrl", "")
                            
                            logger.info(f"Video generation completed, videoUrl={raw_video_url}, task_id={task_id}")
                            
                            if raw_video_url:
                                # 使用 process_url 处理 URL
                                video_url = await processor.process_url(raw_video_url, "video")
                                if raw_thumbnail_url:
                                    thumbnail_url = await processor.process_url(raw_thumbnail_url, "image")
                                
                                task.progress = 100
                                break

                except Exception as e:
                    logger.warning(f"Failed to parse video response line: {e}")
                    continue

            if video_url:
                task.status = "completed"
                task.video_url = video_url
                task.thumbnail_url = thumbnail_url
                task.progress = 100
                logger.info(f"Video task completed: {task_id}, url={video_url}")
            else:
                task.status = "failed"
                task.error = "No video URL in response"
                # 打印最后一条响应数据用于调试
                if last_response_data:
                    logger.error(f"Video task failed: {task_id} - Last response data: {last_response_data}")
                else:
                    logger.error(f"Video task failed: {task_id} - No response data received")
        finally:
            # 清理 processor 资源
            await processor.close()

    except Exception as e:
        task.status = "failed"
        task.error = str(e)
        logger.error(f"Video task error: {task_id} - {e}")


@router.post("/videos")
async def create_video_generation(
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    创建视频生成任务（异步）
    
    支持两种请求格式：
    1. multipart/form-data（支持文件上传）
    2. application/json（纯 JSON 请求）
    
    立即返回任务 ID，可通过 GET /v1/videos/{task_id} 查询进度
    """
    # 检测请求类型
    content_type = request.headers.get("content-type", "").lower()
    
    model = None
    prompt = None
    aspect_ratio = "3:2"
    seconds = 6
    size = "720P"
    input_reference = None
    
    # JSON 请求
    if "application/json" in content_type:
        try:
            body = await request.json()
            model = body.get("model")
            prompt = body.get("prompt")
            aspect_ratio = body.get("aspect_ratio", "3:2")
            seconds = body.get("seconds", 6)
            size = body.get("size", "720P")
        except Exception as e:
            raise ValidationException(
                message=f"Invalid JSON body: {str(e)}",
                param="body",
                code="invalid_json",
            )
    # multipart/form-data 请求
    else:
        try:
            form = await request.form()
            model = form.get("model")
            prompt = form.get("prompt")
            aspect_ratio = form.get("aspect_ratio", "3:2")
            seconds_str = form.get("seconds", "6")
            seconds = int(seconds_str) if seconds_str else 6
            size = form.get("size", "720P")
            input_reference = form.get("input_reference")
        except Exception as e:
            raise ValidationException(
                message=f"Invalid form data: {str(e)}",
                param="form",
                code="invalid_form",
            )
    
    # 验证必填字段
    if not model:
        raise ValidationException(
            message="model is required",
            param="model",
            code="missing_model",
        )
    if not prompt:
        raise ValidationException(
            message="prompt is required",
            param="prompt",
            code="missing_prompt",
        )
    # 验证参数
    aspect_ratio, video_length, resolution_name = _validate_video_params(
        model, aspect_ratio, seconds, size
    )

    # 获取 token
    token_mgr = await get_token_manager()
    await token_mgr.reload_if_stale()

    pool_candidates = ModelService.pool_candidates_for_model(model)
    token_info = token_mgr.get_token_for_video(
        resolution=resolution_name,
        video_length=video_length,
        pool_candidates=pool_candidates,
    )

    if not token_info:
        raise AppException(
            message="No available tokens. Please try again later.",
            code="rate_limit_exceeded",
            status_code=429,
        )

    token = token_info.token
    if token.startswith("sso="):
        token = token[4:]

    # 处理参考图
    image_url = None
    if input_reference:
        try:
            # 检查是否是 UploadFile 对象
            if hasattr(input_reference, 'read'):
                # 读取文件内容
                file_content = await input_reference.read()
                
                # 转换为 base64
                import base64
                base64_data = base64.b64encode(file_content).decode()
                content_type = getattr(input_reference, 'content_type', 'image/jpeg')
                data_uri = f"data:{content_type};base64,{base64_data}"

                # 上传图片
                upload_service = UploadService()
                try:
                    _, file_uri = await upload_service.upload(data_uri, token)
                    image_url = f"https://assets.grok.com/{file_uri}"
                    logger.info(f"Reference image uploaded: {image_url}")
                finally:
                    await upload_service.close()
        except Exception as e:
            logger.error(f"Failed to upload reference image: {e}")
            raise ValidationException(
                message=f"Failed to upload reference image: {str(e)}",
                param="input_reference",
                code="upload_failed",
            )

    # 创建任务
    task_id = f"grok:{uuid.uuid4()}"
    task = VideoTask(task_id, model, prompt)
    task.aspect_ratio = aspect_ratio
    task.video_length = video_length
    task.size = size
    _VIDEO_TASKS[task_id] = task

    # 启动后台任务
    background_tasks.add_task(
        _process_video_task,
        task_id,
        token,
        prompt,
        aspect_ratio,
        video_length,
        resolution_name,
        "normal",
        image_url,
    )

    logger.info(f"Video task created: {task_id}, model={model}, prompt='{prompt[:50]}...'")

    return JSONResponse(content=task.to_dict())


@router.get("/videos/{task_id}")
async def get_video_generation(task_id: str):
    """
    查询视频生成任务状态
    
    返回任务进度和结果
    """
    task = _VIDEO_TASKS.get(task_id)
    if not task:
        raise ValidationException(
            message=f"Task {task_id} not found",
            param="task_id",
            code="task_not_found",
        )

    return JSONResponse(content=task.to_dict())


@router.delete("/videos/{task_id}")
async def cancel_video_generation(task_id: str):
    """
    取消视频生成任务
    """
    task = _VIDEO_TASKS.get(task_id)
    if not task:
        raise ValidationException(
            message=f"Task {task_id} not found",
            param="task_id",
            code="task_not_found",
        )

    if task.status in ("completed", "failed"):
        return JSONResponse(
            content={"message": f"Task already {task.status}", "task": task.to_dict()}
        )

    task.status = "cancelled"
    logger.info(f"Video task cancelled: {task_id}")

    return JSONResponse(content={"message": "Task cancelled", "task": task.to_dict()})


__all__ = ["router"]
