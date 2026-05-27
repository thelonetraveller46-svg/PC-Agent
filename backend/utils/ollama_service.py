"""
LM Studio Service — interacts with the LM Studio OpenAI-compatible API.

Previously named OllamaService; backward-compat alias kept so existing
imports (`from backend.utils.ollama_service import ollama_service`) continue
to work without touching every capability file.
"""
import httpx
import json
from backend.config import settings
import logging

logger = logging.getLogger(__name__)


class LMStudioService:
    """Service to communicate with a local LM Studio instance via its OpenAI-compatible API."""

    def __init__(self):
        self.base_url = settings.OLLAMA_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.LLM_TIMEOUT
        logger.info(
            "LMStudioService initialised — URL: %s  Model: %s  Timeout: %.0fs",
            self.base_url, self.model, self.timeout,
        )

    async def generate_response(self, prompt: str, system_prompt: str = "") -> str:
        """
        Generate a response from LM Studio using the OpenAI chat-completions endpoint.
        Returns an empty string on error so callers can fall through to their own fallback.
        """
        if not settings.USE_LOCAL_LLM:
            return ""

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": 0.3,
            "top_p": 0.9,
        }

        url = f"{self.base_url}/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                if response.status_code != 200:
                    logger.error(f"LM Studio API Error {response.status_code}: {response.text}")
                response.raise_for_status()

                result = response.json()
                choices = result.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
        except httpx.ConnectError:
            logger.error(
                "LM Studio connection refused at %s — is LM Studio running with the "
                "OpenAI-compatible API enabled?", url
            )
            return ""
        except httpx.TimeoutException:
            logger.error(
                "LM Studio request timed out after %.0f s (model: %s). "
                "Consider increasing LLM_TIMEOUT in your .env file.",
                self.timeout, self.model,
            )
            return ""
        except Exception as e:
            logger.error("LM Studio error: %s", str(e))
            return ""

    async def check_connection(self) -> bool:
        """Check whether LM Studio is reachable and the model is loaded.

        Strategy:
          1. Try GET /v1/models  (standard OpenAI path, may return 404 on some LM Studio builds)
          2. If that fails, fall back to a lightweight POST /v1/chat/completions probe.
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # -- Stage 1: model list --
                try:
                    r = await client.get(f"{self.base_url}/models")
                    if r.status_code == 200:
                        data = r.json()
                        models = [m.get("id", "") for m in data.get("data", [])]
                        logger.info("LM Studio reachable. Available models: %s", models)
                        if models and self.model not in models:
                            logger.warning(
                                "Configured model '%s' not in LM Studio model list %s. "
                                "Ensure the correct model is loaded.", self.model, models
                            )
                        return True
                except Exception:
                    pass  # fall through to stage 2

                # -- Stage 2: minimal chat completion probe --
                probe_payload = {
                    "model": self.model,
                    "messages": [{"role": "user", "content": "ping"}],
                    "stream": False,
                    "max_tokens": 1,
                }
                r2 = await client.post(f"{self.base_url}/chat/completions", json=probe_payload)
                if r2.status_code == 200:
                    logger.info("LM Studio reachable via chat/completions probe (model: %s).", self.model)
                    return True
                logger.warning("LM Studio probe returned HTTP %s.", r2.status_code)
                return False
        except Exception as exc:
            logger.debug("LM Studio connection check failed: %s", exc)
            return False


# Singleton — use `ollama_service` OR `lm_studio_service` (both are the same object)
lm_studio_service = LMStudioService()
ollama_service = lm_studio_service   # backward-compatible alias
