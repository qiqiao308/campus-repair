"""大模型调用封装：OpenAI 兼容接口，失败时全部降级到规则引擎。

模型输出只作为"建议"进入状态，最终工单参数仍由 Pydantic 校验与业务服务确认。
"""
from __future__ import annotations

import json
import logging
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.llm_model
        self.timeout = settings.llm_timeout_seconds
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature
        self._client = None
        key = settings.llm_api_key.get_secret_value()
        if key:
            try:
                from openai import OpenAI

                self._client = OpenAI(
                    api_key=key,
                    base_url=settings.llm_base_url,
                    timeout=self.timeout,
                    max_retries=1,
                )
            except Exception as exc:  # pragma: no cover - 依赖缺失时降级
                logger.warning("大模型客户端初始化失败，使用规则引擎: %s", exc)

    @property
    def available(self) -> bool:
        return self._client is not None

    def chat_json(self, system: str, user: str) -> dict[str, Any] | None:
        if not self._client:
            return None
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            data = json.loads(content)
            return data if isinstance(data, dict) else None
        except Exception as exc:
            logger.warning("大模型结构化调用失败，降级规则引擎: %s", exc)
            return None

    def chat_text(self, system: str, user: str) -> str | None:
        if not self._client:
            return None
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return (response.choices[0].message.content or "").strip() or None
        except Exception as exc:
            logger.warning("大模型对话调用失败，降级规则引擎: %s", exc)
            return None


_client: LLMClient | None = None


def get_llm() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
