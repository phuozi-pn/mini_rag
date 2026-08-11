import uuid
from pathlib import Path


class LocalFileStorage:
    def __init__(self, base_path: str) -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save(self, content: bytes, original_filename: str) -> str:
        suffix = Path(original_filename).suffix.lower()
        stored_name = f"{uuid.uuid4()}{suffix}"
        (self.base_path / stored_name).write_bytes(content)
        return stored_name

    def read(self, uri: str) -> bytes:
        return (self.base_path / uri).read_bytes()

    def delete(self, uri: str) -> None:
        (self.base_path / uri).unlink(missing_ok=True)
