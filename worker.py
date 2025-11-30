import os
import asyncio
import logging
import httpx
from arq.connections import RedisSettings
from dotenv import load_dotenv

from generate_video_logic import generate as run_generation_logic
from s3_client import upload_file_to_s3

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
logger = logging.getLogger("WORKER")


async def generate_video(
    ctx, video_id, text, voice, subtitle_style_id, subtitle_position
):
    api_url = os.getenv("API_URL", "http://127.0.0.1:8000")
    worker_token = os.getenv("WORKER_SECRET_TOKEN")
    headers = {"X-Worker-Token": worker_token}

    logger.info(f"task {video_id} start")

    local_video_path = None
    try:
        async with httpx.AsyncClient() as client:
            await client.patch(
                f"{api_url}/videos/{video_id}/status",
                headers=headers,
                json={"status": "processing"},
            )

        logger.info("render start")

        local_video_path = await asyncio.to_thread(
            run_generation_logic,
            input_text=text,
            input_voice=voice,
            subtitle_style_id=subtitle_style_id,
            subtitle_position=subtitle_position,
        )

        logger.info(f"video saved: {local_video_path}")

        s3_filename = f"{video_id}.mp4"
        logger.info("upload to s3")

        public_url = await asyncio.to_thread(
            upload_file_to_s3, local_video_path, s3_filename
        )

        if os.path.exists(local_video_path):
            os.remove(local_video_path)
            logger.info("local file removed")

        logger.info(f"done. url: {public_url}")
        async with httpx.AsyncClient() as client:
            await client.patch(
                f"{api_url}/videos/{video_id}/status",
                headers=headers,
                json={
                    "status": "completed",
                    "video_url": public_url,
                    "thumbnail_url": "https://placehold.co/600x400/png",
                },
            )

    except Exception as e:
        logger.error(f"error: {e}", exc_info=True)
        async with httpx.AsyncClient() as client:
            await client.patch(
                f"{api_url}/videos/{video_id}/status",
                headers=headers,
                json={"status": "failed"},
            )
        raise e
    finally:
        # cleanup
        try:
            if local_video_path:
                job_dir = os.path.dirname(local_video_path)
                temp_root = os.path.join(os.path.dirname(__file__), "temp")
                if job_dir.startswith(temp_root) and os.path.basename(
                    job_dir
                ).startswith("job_"):
                    for f in os.listdir(job_dir):
                        try:
                            os.remove(os.path.join(job_dir, f))
                        except Exception:
                            pass
                    try:
                        os.rmdir(job_dir)
                    except Exception:
                        pass
        except Exception:
            pass


class WorkerSettings:
    redis_settings = RedisSettings(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        password=os.getenv("REDIS_PASSWORD"),
    )
    functions = [generate_video]
    max_jobs = 2
    job_timeout_seconds = 1200
