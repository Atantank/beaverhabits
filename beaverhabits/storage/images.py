import asyncio
import uuid
from pathlib import Path
from uuid import UUID

from beaverhabits.configs import USER_DATA_FOLDER
from beaverhabits.storage.storage import ImageObject, ImageStorage


class FileImageStorage(ImageStorage):
    def __init__(self, folder: str | Path | None = None) -> None:
        base = Path(folder if folder is not None else USER_DATA_FOLDER)
        self.folder = base / "images"

    async def save(self, byte_data: bytes) -> ImageObject:
        if not byte_data:
            raise ValueError("Byte data must not be empty")
        image_id = str(uuid.uuid4())
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / image_id
        await asyncio.to_thread(path.write_bytes, byte_data)
        return ImageObject(id=image_id, url=f"/assets/{image_id}")

    async def get(self, uuid: str) -> ImageObject | None:
        try:
            UUID(uuid)
        except ValueError:
            return None
        path = self.folder / uuid
        if not path.is_file():
            return None
        blob = await asyncio.to_thread(path.read_bytes)
        return ImageObject(id=uuid, url=f"/assets/{uuid}", blob=blob)
