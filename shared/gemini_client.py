"""Resilient Google Gemini API client wrapper with structured JSON support."""

import json
from typing import Any, Optional, Type
from pydantic import BaseModel

from shared.config import Config
from shared.logging_config import get_logger

logger = get_logger(__name__)


class GeminiClientError(Exception):
    """Raised when a Gemini API call fails or cannot be parsed."""


class GeminiClient:
    """Wrapper around the google-genai SDK for text and structured JSON generation."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (api_key or Config.GEMINI_API_KEY).strip()
        self.model = model or Config.GEMINI_MODEL
        self._client = None

        if not self.api_key or self.api_key == "your_api_key_here":
            raise GeminiClientError(
                "GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key."
            )

        try:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
        except Exception as exc:
            logger.error("Failed to initialize Google GenAI client: %s", exc)
            raise GeminiClientError(f"Failed to initialize Gemini client: {exc}") from exc

    def generate_text(self, prompt: str, temperature: float = 0.2) -> str:
        """Generate plain text from a prompt."""
        try:
            from google.genai import types
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )
            if not response or not response.text:
                raise GeminiClientError("Gemini returned an empty response.")
            return response.text.strip()
        except GeminiClientError:
            raise
        except Exception as exc:
            logger.error("Gemini generate_text error: %s", exc)
            raise GeminiClientError(f"Gemini API error: {exc}") from exc

    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        temperature: float = 0.1,
    ) -> BaseModel:
        """Generate a structured response validated against a Pydantic model."""
        try:
            from google.genai import types
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                ),
            )
            if not response or not response.text:
                raise GeminiClientError("Gemini returned an empty structured response.")

            data: Any = json.loads(response.text)
            return response_schema.model_validate(data)
        except GeminiClientError:
            raise
        except json.JSONDecodeError as exc:
            logger.error("Failed to parse Gemini JSON output: %s", exc)
            raise GeminiClientError(f"Invalid JSON returned by Gemini: {exc}") from exc
        except Exception as exc:
            logger.error("Gemini generate_structured error: %s", exc)
            raise GeminiClientError(f"Gemini structured output error: {exc}") from exc
