import logging
import time

import httpx

from app.domain.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class OpenAICompatibleEmbeddingClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        batch_size: int,
        timeout: float,
        max_retries: int = 2,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._batch_size = batch_size
        self._timeout = timeout
        self._max_retries = max_retries

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not self._api_key:
            raise ExternalServiceError("未配置 EMBEDDING_API_KEY")
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            vectors.extend(self._embed_batch(batch))
        return vectors

    def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                return self._request(batch)
            except ExternalServiceError as exc:
                last_error = exc
                if attempt < self._max_retries:
                    wait = 2**attempt
                    logger.warning(
                        "Embedding 调用失败，%d 秒后重试 (%d/%d): %s",
                        wait,
                        attempt + 1,
                        self._max_retries,
                        exc,
                    )
                    time.sleep(wait)
        raise last_error if last_error else ExternalServiceError()

    def _request(self, batch: list[str]) -> list[list[float]]:
        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.post(
                    f"{self._base_url}/embeddings",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={"model": self._model, "input": batch},
                )
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Embedding 服务连接失败: {exc}") from exc
        if response.status_code in _RETRYABLE_STATUS:
            raise ExternalServiceError(
                f"Embedding 服务暂时不可用 (HTTP {response.status_code})"
            )
        if response.status_code >= 400:
            raise ExternalServiceError(
                f"Embedding 服务返回错误 (HTTP {response.status_code}): "
                f"{response.text[:200]}"
            )
        items = sorted(response.json()["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in items]
