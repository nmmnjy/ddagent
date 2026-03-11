"""Ollama model client wrapper."""

from typing import Any, Generator, Optional

from loguru import logger

from config.exceptions import ModelException
from config.settings import settings

try:
    import ollama  # type: ignore
except Exception:  # pragma: no cover - environment dependent
    ollama = None


class OllamaClient:
    def __init__(
        self,
        host: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.host = host or settings.ollama_host
        self.model = model or settings.ollama_model
        self.timeout = timeout or settings.ollama_timeout

        if ollama and self.host:
            ollama.configure(host=self.host)

        logger.info(f"OllamaClient initialized host={self.host} model={self.model}")

    @staticmethod
    def _ensure_ollama_installed() -> None:
        if ollama is None:
            raise ModelException("`ollama` package is not installed. Please install dependencies first.")

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        stream: bool = False,
        options: Optional[dict] = None,
        keep_alive: str = "5m",
    ) -> str | Generator[str, None, None]:
        self._ensure_ollama_installed()

        try:
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = ollama.chat(  # type: ignore[union-attr]
                model=model or self.model,
                messages=messages,
                stream=stream,
                options=options or {"temperature": 0.7, "top_p": 0.9},
                keep_alive=keep_alive,
            )

            if stream:
                return self._stream_generator(response)

            return response["message"]["content"]
        except ModelException:
            raise
        except Exception as exc:
            logger.error(f"Ollama generate failed: {exc}")
            raise ModelException(f"Model generation failed: {exc}")

    def _stream_generator(self, response: Any) -> Generator[str, None, None]:
        try:
            for chunk in response:
                if "message" in chunk and "content" in chunk["message"]:
                    yield chunk["message"]["content"]
        except Exception as exc:
            logger.error(f"Stream generation failed: {exc}")
            raise ModelException(f"Stream generation failed: {exc}")

    async def generate_async(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        stream: bool = False,
        options: Optional[dict] = None,
        keep_alive: str = "5m",
    ) -> str | Generator[str, None, None]:
        import asyncio

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate(prompt, system, model, stream, options, keep_alive),
        )

    def chat(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        stream: bool = False,
        options: Optional[dict] = None,
    ) -> str | Generator[str, None, None]:
        self._ensure_ollama_installed()

        try:
            response = ollama.chat(  # type: ignore[union-attr]
                model=model or self.model,
                messages=messages,
                stream=stream,
                options=options or {"temperature": 0.7},
            )

            if stream:
                return self._stream_generator(response)

            return response["message"]["content"]
        except ModelException:
            raise
        except Exception as exc:
            logger.error(f"Ollama chat failed: {exc}")
            raise ModelException(f"Chat failed: {exc}")

    def is_available(self) -> bool:
        if ollama is None:
            return False
        try:
            ollama.list()  # type: ignore[union-attr]
            return True
        except Exception as exc:
            logger.warning(f"Ollama unavailable: {exc}")
            return False

    def list_models(self) -> list[str]:
        self._ensure_ollama_installed()
        try:
            models = ollama.list()  # type: ignore[union-attr]
            return [m["name"] for m in models.get("models", [])]
        except Exception as exc:
            logger.error(f"List models failed: {exc}")
            raise ModelException(f"List models failed: {exc}")

    def pull_model(self, model_name: str) -> bool:
        self._ensure_ollama_installed()
        try:
            logger.info(f"Pulling model: {model_name}")
            ollama.pull(model_name)  # type: ignore[union-attr]
            return True
        except Exception as exc:
            logger.error(f"Pull model failed: {exc}")
            raise ModelException(f"Pull model failed: {exc}")


_ollama_client: Optional[OllamaClient] = None


def get_ollama_client() -> OllamaClient:
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
