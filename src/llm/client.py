"""LLM API client wrapper with provider abstraction."""

import time
from typing import Optional
from src.config import config


class LLMError(Exception):
    """Base exception for LLM operations."""

    pass


class LLMClient:
    """Provider-agnostic LLM client with retry logic."""

    def __init__(self):
        """Initialize the LLM client."""
        config.validate()
        self.provider = config.LLM_PROVIDER
        self.model = config.LLM_MODEL
        self.api_key = config.LLM_API_KEY
        self.max_retries = 3
        self.retry_delays = [1, 2, 4]  # seconds

        if self.provider == "anthropic":
            try:
                from anthropic import Anthropic

                self.client = Anthropic(api_key=self.api_key)
            except ImportError:
                raise LLMError(
                    "anthropic SDK not installed. Install with: pip install anthropic"
                )
        else:
            raise LLMError(f"Provider '{self.provider}' not yet supported.")

    def complete(
        self, system_prompt: str, user_prompt: str, max_tokens: int = 4096
    ) -> str:
        """Send a prompt to the LLM and return the text response.

        Args:
            system_prompt: System message defining the LLM's role
            user_prompt: The user's question or request
            max_tokens: Maximum tokens in the response

        Returns:
            The LLM's text response

        Raises:
            LLMError: If the request fails after retries
        """
        for attempt in range(self.max_retries):
            try:
                if self.provider == "anthropic":
                    message = self.client.messages.create(
                        model=self.model,
                        max_tokens=max_tokens,
                        system=system_prompt,
                        messages=[{"role": "user", "content": user_prompt}],
                    )
                    return message.content[0].text

            except Exception as e:
                if attempt < self.max_retries - 1:
                    delay = self.retry_delays[attempt]
                    print(
                        f"LLM request failed (attempt {attempt + 1}/{self.max_retries}). "
                        f"Retrying in {delay}s..."
                    )
                    time.sleep(delay)
                else:
                    raise LLMError(f"LLM request failed after {self.max_retries} retries: {e}")

        raise LLMError("Unexpected error in complete()")

    def complete_with_tools(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: list[dict],
        max_tokens: int = 4096,
    ) -> dict:
        """Send a prompt with tool definitions to the LLM.

        Args:
            system_prompt: System message defining the LLM's role
            user_prompt: The user's question or request
            tools: List of tool definitions (OpenAI-compatible format)
            max_tokens: Maximum tokens in the response

        Returns:
            Structured response with possible tool calls

        Raises:
            LLMError: If the request fails after retries
        """
        for attempt in range(self.max_retries):
            try:
                if self.provider == "anthropic":
                    message = self.client.messages.create(
                        model=self.model,
                        max_tokens=max_tokens,
                        system=system_prompt,
                        tools=tools,
                        messages=[{"role": "user", "content": user_prompt}],
                    )
                    return {
                        "content": message.content,
                        "stop_reason": message.stop_reason,
                    }

            except Exception as e:
                if attempt < self.max_retries - 1:
                    delay = self.retry_delays[attempt]
                    print(
                        f"LLM request failed (attempt {attempt + 1}/{self.max_retries}). "
                        f"Retrying in {delay}s..."
                    )
                    time.sleep(delay)
                else:
                    raise LLMError(f"LLM request failed after {self.max_retries} retries: {e}")

        raise LLMError("Unexpected error in complete_with_tools()")


# Global client instance
_client: Optional[LLMClient] = None


def get_client() -> LLMClient:
    """Get or create the global LLM client."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
