import os
import random
import uuid
import logging
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def prepare_background_video(
    bg_videos_path: str, audio_path: str, temp_path: str, max_cycles: int = 1000
):
    """Select and render background video matching audio length.
    Returns path to rendered video.
    """
    logging.info("select bg videos")
    os.makedirs(temp_path, exist_ok=True)

    files = [f for f in os.listdir(bg_videos_path) if f.lower().endswith(".mp4")]
    if not files:
        raise FileNotFoundError(f"no mp4 in {bg_videos_path}")

    try:
        with AudioFileClip(audio_path) as audio_clip:
            audio_duration = audio_clip.duration
        logging.info(f"audio dur: {audio_duration:.2f}s")
    except Exception as e:
        logging.error(f"audio error: {e}")
        raise

    random.shuffle(files)
    selected_paths = []
    combined_duration = 0.0
    idx = 0

    while combined_duration < audio_duration:
        fname = files[idx % len(files)]
        path = os.path.join(bg_videos_path, fname)
        try:
            with VideoFileClip(path) as clip:
                dur = clip.duration
            selected_paths.append(path)
            combined_duration += dur
            logging.info(f"add: {fname} ({dur:.2f}s)")
        except Exception as e:
            logging.warning(f"skip {fname}: {e}")

        idx += 1
        if idx > max_cycles:
            break

    concatenated_path = os.path.join(temp_path, f"bg_{uuid.uuid4()}.mp4")
    logging.info(f"render out: {concatenated_path}")

    clips_objects = []
    final_clip = None

    try:
        for p in selected_paths:
            clips_objects.append(VideoFileClip(p))

        if len(clips_objects) > 1:
            full_clip = concatenate_videoclips(clips_objects)
        else:
            full_clip = clips_objects[0]
        final_clip = full_clip.subclipped(0, audio_duration)

        with AudioFileClip(audio_path) as audio_clip:
            final_clip = final_clip.with_audio(audio_clip)

            logging.info(f"write: {concatenated_path}")

            final_clip.write_videofile(
                concatenated_path,
            )

    except Exception as e:
        logging.error(f"render error: {e}", exc_info=True)
        raise
    finally:
        if final_clip:
            final_clip.close()
        for c in clips_objects:
            c.close()

    return concatenated_path
