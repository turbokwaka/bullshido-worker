import numpy as np
import whisper_timestamped as whisper
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip
from moviepy import ImageClip
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
import logging

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BASE_DIR, "assets", "fonts")


def make_caption_image(
    text: str,
    style_id: int = 1,
    font_path: str = os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"),
    font_size: int = 72,
):
    font = ImageFont.truetype(font_path, font_size)

    dummy_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bbox = dummy_draw.textbbox((0, 0), text, font=font, anchor="mm")

    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    base_pad_x = 60
    base_pad_y = 30

    if style_id in (3, 4, 5):
        pad_x = base_pad_x
        pad_y = int(base_pad_y * 1.2)
    else:
        pad_x = base_pad_x // 2
        pad_y = base_pad_y

    img_w = int(text_w + 2 * pad_x)
    img_h = int(text_h + 2 * pad_y)

    center_x = img_w // 2
    center_y = img_h // 2

    img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if style_id == 1:
        shadow_offset = int(font_size * 0.08)
        draw.text(
            (center_x, center_y + shadow_offset),
            text,
            font=font,
            fill="black",
            anchor="mm",
        )
        draw.text((center_x, center_y), text, font=font, fill="white", anchor="mm")

    elif style_id == 2:
        shadow_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        shadow_draw = ImageDraw.Draw(shadow_layer)
        shadow_offset = int(font_size * 0.05)
        shadow_draw.text(
            (center_x, center_y + shadow_offset),
            text,
            font=font,
            fill="black",
            anchor="mm",
        )
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=8))

        img = Image.alpha_composite(img, shadow_layer)
        draw = ImageDraw.Draw(img)
        draw.text((center_x, center_y), text, font=font, fill="white", anchor="mm")

    elif style_id == 3:
        draw.rounded_rectangle([0, 0, img_w, img_h], radius=img_h // 2, fill="white")
        draw.text((center_x, center_y), text, font=font, fill="black", anchor="mm")

    elif style_id == 4:
        draw.rounded_rectangle(
            [0, 0, img_w, img_h], radius=img_h // 2, fill=(230, 0, 0, 255)
        )

        shadow_offset = int(font_size * 0.06)
        draw.text(
            (center_x, center_y + shadow_offset),
            text,
            font=font,
            fill="black",
            anchor="mm",
        )
        draw.text((center_x, center_y), text, font=font, fill="white", anchor="mm")

    elif style_id == 5:
        draw.rounded_rectangle(
            [0, 0, img_w, img_h], radius=img_h // 2, fill=(0, 190, 255, 255)
        )

        shadow_offset = int(font_size * 0.06)
        draw.text(
            (center_x, center_y + shadow_offset),
            text,
            font=font,
            fill="black",
            anchor="mm",
        )
        draw.text((center_x, center_y), text, font=font, fill="white", anchor="mm")

    elif style_id == 6:
        text_color = (255, 255, 0, 255)
        glow_color = (255, 100, 0, 255)

        glow_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)

        for offset in range(2):
            glow_draw.text(
                (center_x, center_y), text, font=font, fill=glow_color, anchor="mm"
            )

        glow_blurred = glow_layer.filter(ImageFilter.GaussianBlur(radius=10))

        img = Image.alpha_composite(img, glow_blurred)
        draw = ImageDraw.Draw(img)

        draw.text((center_x, center_y), text, font=font, fill=text_color, anchor="mm")

    else:
        draw.text(
            (center_x, center_y),
            text,
            font=font,
            fill="white",
            stroke_width=2,
            stroke_fill="black",
            anchor="mm",
        )

    return img


def split_segments_to_short_phrases(result, words_per_chunk=1):
    short_subs = []

    for seg in result["segments"]:
        words = seg.get("words", [])
        if not words:
            continue

        for i in range(0, len(words), words_per_chunk):
            chunk = words[i : i + words_per_chunk]
            start_time = float(chunk[0]["start"])
            end_time = float(chunk[-1]["end"])
            text = " ".join([w["text"].strip() for w in chunk])
            short_subs.append(((start_time, end_time), text))

    return short_subs


def transcribe_and_subtitle_video(
    video_path: str,
    output_path: str,
    font_size: int = 72,
    lang: str = "en",
    model_name: str = "tiny",
    style_id: int = 1,
    subtitle_position: str = "center",
):
    if not os.path.exists(video_path):
        logging.error(f"video not found: {video_path}")
        return

    model = whisper.load_model(model_name, device="cpu")
    result = whisper.transcribe(model, video_path, language=lang, verbose=False)

    subtitles = split_segments_to_short_phrases(result, words_per_chunk=1)

    logging.info("Loading video clip...")
    with VideoFileClip(video_path) as clip:
        clip = clip.subclipped(0, None).with_volume_scaled(0.8)

        subtitle_clips = []
        logging.info(f"Generating {len(subtitles)} subtitles (Style {style_id})...")

        for (start, end), text in subtitles:
            img = make_caption_image(
                text=text,
                style_id=style_id,
                font_path=os.path.join(FONTS_DIR, "Montserrat-Bold.ttf"),
                font_size=font_size,
            )
            img_array = np.array(img)

            img_h = img_array.shape[0]
            margin_frac = 0.12
            pos_name = (subtitle_position or "").lower()
            if pos_name == "top":
                y_pos = int(clip.h * margin_frac)
            elif pos_name == "bottom":
                y_pos = int(clip.h * (1 - margin_frac) - img_h)
            else:
                y_pos = int(clip.h / 2 - img_h / 2)

            txt = (
                ImageClip(img_array, transparent=True)
                .with_start(float(start))
                .with_duration(float(end - start))
                .with_position(("center", y_pos))
                .resized(lambda t: 0.8 + 0.1 * min(1, t / 0.1))
            )
            subtitle_clips.append(txt)

        final_video = CompositeVideoClip([clip] + subtitle_clips)

        logging.info(f"Rendering to {output_path}...")
        final_video.write_videofile(f"{output_path}")
