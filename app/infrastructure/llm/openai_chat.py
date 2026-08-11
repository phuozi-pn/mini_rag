import logging
import time

import httpx

from app.domain.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class OpenAICompatibleChatClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        temperature: float = 0.2,
        max_retries: int = 2,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._temperature = temperature
        self._max_retries = max_retries

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        if not self._api_key:
            raise ExternalServiceError("Chat API key is not configured")
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                return self._request(system_prompt, user_prompt)
            except ExternalServiceError as exc:
                last_error = exc
                if attempt < self._max_retries:
                    wait = 2**attempt
                    logger.warning(
                        "Chat调用失败，%d秒后重试(%d/%d)，错误：%s",
                        wait,
                        attempt + 1,
                        self._max_retries,
                        exc,
                    )
                    time.sleep(wait)
        raise (
            last_error if last_error else ExternalServiceError("Chat调用失败，未知错误")
        )

    def _request(self, system_prompt: str, user_prompt: str) -> str:
        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": self._temperature,
                    },
                )
        except httpx.RequestError as exc:
            raise ExternalServiceError(f"Chat请求失败，错误：{exc}") from exc
        if response.status_code in _RETRYABLE_STATUS_CODES:
            raise ExternalServiceError(
                f"Chat服务器暂时不可用（HTTP {response.status_code}）"
            )
        if response.status_code >= 400:
            raise ExternalServiceError(
                f"Chat请求失败（HTTP {response.status_code}）：{response.text[:200]}"
            )

        choices = response.json().get("choices") or []
        if not choices:
            raise ExternalServiceError("Chat响应中未包含choices字段")
        content = (choices[0].get("message", {}).get("content") or "").strip()
        if not content:
            raise ExternalServiceError("Chat服务返回空答案")

        return content
