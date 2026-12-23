"""Lazy-loading PaddleOCR adapter for scanned PDF resumes."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import ServiceNotConfiguredError


class PaddleOCRProvider:
    """Extracts text from scanned page images using PaddleOCR (loaded lazily)."""

    def __init__(self, *, lang: str = "en", use_angle_cls: bool = True) -> None:
        self._lang = lang
        self._use_angle_cls = use_angle_cls
        self._ocr: Any | None = None

    def _load_engine(self) -> Any:
        if self._ocr is None:
            try:
                from paddleocr import PaddleOCR
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "PaddleOCR is not installed. Install optional OCR extras with 'pip install .[ocr]'."
                ) from exc
            self._ocr = PaddleOCR(
                use_angle_cls=self._use_angle_cls,
                lang=self._lang,
                show_log=False,
            )
        return self._ocr

    def extract_text_from_image(self, image_bytes: bytes) -> str:
        if not image_bytes:
            return ""
        try:
            import numpy as np
            from PIL import Image
        except ImportError as exc:
            raise ServiceNotConfiguredError(
                "Pillow/NumPy are required for PaddleOCR image decoding."
            ) from exc
        from io import BytesIO

        image = np.array(Image.open(BytesIO(image_bytes)).convert("RGB"))
        engine = self._load_engine()
        result = engine.ocr(image, cls=self._use_angle_cls)
        lines: list[str] = []
        for page_result in result or []:
            for entry in page_result or []:
                if len(entry) >= 2 and entry[1]:
                    text = str(entry[1][0]).strip()
                    if text:
                        lines.append(text)
        return "\n".join(lines)
