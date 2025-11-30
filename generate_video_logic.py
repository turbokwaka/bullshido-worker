# generate_video.py

from urllib.request import urlretrieve
import warnings

from voice_overlay import generate_tts
from subtitles_overlay import transcribe_and_subtitle_video
from video_utils import prepare_background_video

import uuid
import os
import logging

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BIN_DIR = os.path.join(BASE_DIR, "bin")
TEMP_PATH = os.path.join(BASE_DIR, "temp")
INPUT_PATH = os.path.join(BASE_DIR, "input")
BG_VIDEOS_PATH = os.path.join(BASE_DIR, "assets", "bg_videos")

FILES_TO_DOWNLOAD = {
    "voices-v1.0.bin": "https://github.com/nazdridoy/kokoro-tts/releases/download/v1.0.0/voices-v1.0.bin",
    "kokoro-v1.0.onnx": "https://github.com/nazdridoy/kokoro-tts/releases/download/v1.0.0/kokoro-v1.0.onnx",
}


# ensure voice model files exist
def ensure_voice_models():
    os.makedirs(BIN_DIR, exist_ok=True)
    for filename, url in FILES_TO_DOWNLOAD.items():
        path = os.path.join(BIN_DIR, filename)
        if not os.path.exists(path):
            logging.info(f"download {filename}")
            urlretrieve(url, path)
            logging.info(f"downloaded {filename}")


def clear_temp():
    for f in os.listdir(TEMP_PATH):
        try:
            os.remove(os.path.join(TEMP_PATH, f))
        except Exception:
            pass


# main generation function
def generate(
    input_text: str,
    input_voice: str,
    subtitle_style_id: int,
    subtitle_position: str,
):
    logging.info("start")

    ensure_voice_models()

    # create a per-job temporary directory because everything fucks up otherwise(due to asynchronous calls)
    job_dir = os.path.join(TEMP_PATH, f"job_{uuid.uuid4()}")
    os.makedirs(job_dir, exist_ok=True)

    output_audio_path = os.path.join(job_dir, f"{uuid.uuid4()}.wav")
    final_video_path = os.path.join(job_dir, f"final_{uuid.uuid4()}.mp4")

    logging.info("create audio")
    generate_tts(
        text_content=input_text, voice=input_voice, output_wav=output_audio_path
    )

    logging.info("create background video")

    temp_bg = prepare_background_video(
        bg_videos_path=BG_VIDEOS_PATH, temp_path=job_dir, audio_path=output_audio_path
    )
    logging.info(f"bg used: {temp_bg}")

    logging.info("create subtitles")
    transcribe_and_subtitle_video(
        video_path=temp_bg,
        output_path=final_video_path,
        font_size=56,
        lang="en",
        model_name="tiny",
        style_id=subtitle_style_id,
        subtitle_position=subtitle_position,
    )

    logging.info(f"saved: {final_video_path}")

    return final_video_path
