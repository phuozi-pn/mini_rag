import io

from pypdf import PdfReader

from app.domain.exceptions import ValidationError


class DefaultTextExtractor:
    def extract(self, content: bytes, suffix: str) -> str:
        if suffix == ".pdf":
            return self._extract_pdf(content)
        if suffix in {".md", ".txt"}:
            return self._decode(content)
        raise ValidationError(f"不支持解析的文件类型: {suffix}")

    @staticmethod
    def _extract_pdf(content: bytes) -> str:
        reader = PdfReader(io.BytesIO(content))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)

    @staticmethod
    def _decode(content: bytes) -> str:
        for encoding in ("utf-8", "gbk"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        return content.decode("utf-8", errors="replace")
