import os
import boto3
from botocore.exceptions import NoCredentialsError
import logging

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)

S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
S3_PUBLIC_URL = os.getenv("S3_PUBLIC_URL")


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT_URL,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    )


def upload_file_to_s3(local_file_path, object_name):
    s3 = get_s3_client()

    try:
        logging.info(f"upload {local_file_path} to bucket {S3_BUCKET_NAME}")

        s3.upload_file(local_file_path, S3_BUCKET_NAME, object_name)

        url = f"{S3_PUBLIC_URL}/{S3_BUCKET_NAME}/{object_name}"
        logging.info(f"uploaded: {url}")
        return url

    except FileNotFoundError:
        logging.error("file not found")
        raise
    except NoCredentialsError:
        logging.error("s3 credentials error")
        raise
    except Exception as e:
        logging.error(f"s3 error: {e}")
        raise
