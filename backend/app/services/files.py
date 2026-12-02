import os, uuid
from fastapi import UploadFile
from ..config import settings
from .geo import ALLOWED_EXT, GeoError, validate_image


def save_upload(file: UploadFile, kind: str) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise GeoError("Only .jpg, .jpeg or .png files are allowed")
    data = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise GeoError(f"File larger than {settings.max_upload_mb} MB")
    folder = os.path.join(settings.upload_dir, kind)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{uuid.uuid4().hex}{ext}")
    with open(path, "wb") as f:
        f.write(data)
    try:
        validate_image(path)
    except GeoError:
        os.remove(path)
        raise
    return path
