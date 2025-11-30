import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import logging
import warnings
from pathlib import Path

import pytest
from generate_video_logic import generate

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_VIDEO_DIR = os.path.join(BASE_DIR, "input", "bg_videos")

SAMPLE_TEXT = "This is a short test text for smoke pipeline."

logging.basicConfig(
    format="%(asctime)s - %(message)s", datefmt="%H:%M:%S", level=logging.INFO
)
warnings.filterwarnings("ignore")


def test_pipeline_smokel(tmp_path):
    out_dir = Path(tmp_path) / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        result_path = generate(
            input_text=SAMPLE_TEXT,
            input_voice="af_heart",
            subtitle_style_id=0,
            subtitle_position="bottom",
        )
    except Exception as e:
        pytest.fail(f"pipeline failed: {e}")

    assert result_path, "no result path returned"
    assert result_path.endswith(".mp4"), f"unexpected result: {result_path}"
    assert os.path.exists(result_path), f"file not found: {result_path}"
