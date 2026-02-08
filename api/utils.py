import os
import uuid
import boto3
from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile


# ===========================
# AWS CONFIG
# ===========================
AWS_ACCESS_KEY_ID = settings.AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY = settings.AWS_SECRET_ACCESS_KEY
AWS_STORAGE_BUCKET_NAME = settings.AWS_STORAGE_BUCKET_NAME
AWS_S3_REGION_NAME = settings.AWS_S3_REGION_NAME

s3_client = boto3.client(
    "s3",
    region_name=AWS_S3_REGION_NAME,
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
)


# ===========================
# FILENAME HELPERS
# ===========================
def generate_safe_filename(original_name: str) -> str:
    """
    Generates a unique, safe filename using UUID while preserving the extension.
    """
    ext = os.path.splitext(original_name)[1]
    return f"{uuid.uuid4().hex}{ext}"


def upload_to_folder(folder: str, file, original_name: str) -> str:
    """
    Upload file into a specific folder inside S3.
    """
    filename = f"{folder}/{generate_safe_filename(original_name)}"
    return upload_file_to_s3(file, filename)


# ===========================
# FILE UPLOAD / DELETE / URL
# ===========================
def upload_file_to_s3(file, filename: str) -> str:
    """
    Upload a Django InMemoryUploadedFile to S3 using default_storage.
    Returns the stored filename.
    """
    saved_path = default_storage.save(filename, ContentFile(file.read()))
    return saved_path


def get_file_url(filename: str) -> str:
    """
    Get the public or signed URL of a file stored in S3 via django-storages.
    """
    return default_storage.url(filename)


def file_exists(filename: str) -> bool:
    """
    Check if a file exists in the storage backend.
    """
    return default_storage.exists(filename)


def delete_file(filename: str) -> None:
    """
    Delete file via django-storages.
    Safely checks existence.
    """
    if default_storage.exists(filename):
        default_storage.delete(filename)


def force_delete_s3(filename: str) -> None:
    """
    Directly delete from S3 using boto3 (used when default_storage fails).
    """
    try:
        s3_client.delete_object(
            Bucket=AWS_STORAGE_BUCKET_NAME,
            Key=filename
        )
    except Exception:
        pass


# ===========================
# PRESIGNED S3 UPLOAD URL
# ===========================
def generate_presigned_upload_url(filename: str, expires_in: int = 3600):
    """
    Create a presigned POST URL for direct browser uploads to S3.
    """
    presigned = s3_client.generate_presigned_post(
        Bucket=AWS_STORAGE_BUCKET_NAME,
        Key=filename,
        Fields={"acl": "public-read"},
        Conditions=[
            {"acl": "public-read"},
            ["content-length-range", 0, 10 * 1024 * 1024],  # max 10MB
        ],
        ExpiresIn=expires_in,
    )

    return {
        "url": presigned["url"],
        "fields": presigned["fields"],
        "expires_in": expires_in
    }


def generate_signed_url(filename: str, expires_in: int = 3600) -> str:
    """
    Generate a presigned GET URL for downloading/viewing files from S3.
    """
    try:
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': AWS_STORAGE_BUCKET_NAME, 'Key': filename},
            ExpiresIn=expires_in
        )
        return url
    except Exception:
        # Fallback to regular URL if signing fails
        return get_file_url(filename)
