import logging
import os
import subprocess
import uuid

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_PATH = os.path.join(BASE_DIR, "temp")

os.makedirs(TEMP_PATH, exist_ok=True)


def generate_tts(text_content, output_wav, voice="af_heart"):
    out_dir = os.path.dirname(output_wav) or TEMP_PATH
    os.makedirs(out_dir, exist_ok=True)
    temp_txt_path = os.path.join(out_dir, f"{uuid.uuid4()}.txt")

    with open(temp_txt_path, "w", encoding="utf-8") as f:
        f.write(text_content)

    cmd = [
        "kokoro-tts",
        temp_txt_path,
        output_wav,
        "--model",
        os.path.join(BASE_DIR, "bin", "kokoro-v1.0.onnx"),
        "--voices",
        os.path.join(BASE_DIR, "bin", "voices-v1.0.bin"),
        "--voice",
        voice,
    ]

    logging.info(f"run: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        logging.info("tts done")

    except subprocess.CalledProcessError as e:
        logging.error("stdout:")
        logging.error(e.stdout)
        logging.error("stderr:")
        logging.error(e.stderr)
    finally:
        if os.path.exists(temp_txt_path):
            os.remove(temp_txt_path)
