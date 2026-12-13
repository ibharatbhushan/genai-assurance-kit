"""Provider adapters.

One small interface, many model vendors. The toolkit never depends on a
vendor SDK at import time: each SDK is imported lazily, only when that
provider is selected. Install the extras you need, e.g.

    pip install "genai-assurance-kit[anthropic]"
    pip install "genai-assurance-kit[openai]"
    pip install "genai-assurance-kit[gemini]"
    pip install "genai-assurance-kit[all]"
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Completion:
    text: str
    latency_ms: int
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    raw_model: Optional[str] = None


@dataclass
class Provider:
    """Base class. Subclasses implement `_complete`."""

    model: str
    temperature: float = 0.0
    max_tokens: int = 1024
    name: str = field(default="base", init=False)

    def complete(self, system: str, user: str, **kwargs) -> Completion:
        start = time.perf_counter()
        text, in_tok, out_tok = self._complete(system, user, **kwargs)
        latency = int((time.perf_counter() - start) * 1000)
        return Completion(text=text or "", latency_ms=latency,
                          input_tokens=in_tok, output_tokens=out_tok,
                          raw_model=self.model)

    def _complete(self, system: str, user: str, **kwargs):  # pragma: no cover
        raise NotImplementedError


class MockProvider(Provider):
    """Offline provider for demos and CI.

    Returns the `mock_response` (or the n-th item of `mock_responses`) that a
    test case declares, so the whole pipeline can run with no API key.
    """

    def __init__(self, model: str = "mock", **kw):
        super().__init__(model=model, **kw)
        self.name = "mock"

    def _complete(self, system, user, case=None, attempt: int = 0, **kwargs):
        if case is not None:
            many = case.get("mock_responses")
            if many:
                return many[attempt % len(many)], None, None
            if case.get("mock_response") is not None:
                return case["mock_response"], None, None
        return "I don't have enough information to answer that.", None, None


class AnthropicProvider(Provider):
    def __init__(self, model: str, **kw):
        super().__init__(model=model, **kw)
        self.name = "anthropic"
        try:
            import anthropic  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("pip install 'genai-assurance-kit[anthropic]'") from e
        self._client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

    def _complete(self, system, user, **kwargs):  # pragma: no cover - network
        kw = dict(model=self.model, max_tokens=self.max_tokens, system=system,
                  messages=[{"role": "user", "content": user}])
        # Newer SDK versions and models no longer accept `temperature`.
        import inspect
        if "temperature" in inspect.signature(self._client.messages.create).parameters:
            kw["temperature"] = self.temperature
        resp = self._client.messages.create(**kw)
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        usage = getattr(resp, "usage", None)
        return (text,
                getattr(usage, "input_tokens", None),
                getattr(usage, "output_tokens", None))


class OpenAIProvider(Provider):
    """OpenAI, plus any OpenAI-compatible endpoint (Azure OpenAI proxy,
    Ollama, vLLM, LM Studio...) via OPENAI_BASE_URL."""

    def __init__(self, model: str, base_url: Optional[str] = None, **kw):
        super().__init__(model=model, **kw)
        self.name = "openai"
        try:
            from openai import OpenAI  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("pip install 'genai-assurance-kit[openai]'") from e
        base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self._client = OpenAI(base_url=base_url) if base_url else OpenAI()

    def _complete(self, system, user, **kwargs):  # pragma: no cover - network
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": user}]
        try:
            resp = self._client.chat.completions.create(
                model=self.model, messages=messages,
                temperature=self.temperature, max_tokens=self.max_tokens)
        except Exception as e:
            # Some newer reasoning models reject `max_tokens`/`temperature`.
            if "max_tokens" not in str(e) and "temperature" not in str(e):
                raise
            resp = self._client.chat.completions.create(
                model=self.model, messages=messages,
                max_completion_tokens=self.max_tokens)
        usage = getattr(resp, "usage", None)
        return (resp.choices[0].message.content,
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None))


class GeminiProvider(Provider):
    def __init__(self, model: str, **kw):
        super().__init__(model=model, **kw)
        self.name = "gemini"
        try:
            from google import genai  # type: ignore
            from google.genai import types  # type: ignore
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("pip install 'genai-assurance-kit[gemini]'") from e
        self._types = types
        self._client = genai.Client()  # reads GEMINI_API_KEY / GOOGLE_API_KEY

    def _complete(self, system, user, **kwargs):  # pragma: no cover - network
        cfg = self._types.GenerateContentConfig(
            system_instruction=system,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
        )
        resp = self._client.models.generate_content(
            model=self.model, contents=user, config=cfg)
        usage = getattr(resp, "usage_metadata", None)
        return (resp.text,
                getattr(usage, "prompt_token_count", None),
                getattr(usage, "candidates_token_count", None))


DEFAULT_MODELS = {
    # Model names change often. Override with --model or GAK_MODEL.
    "mock": "mock",
    "anthropic": "claude-sonnet-5-5",
}


def get_provider(name: str, model: Optional[str] = None, **kw) -> Provider:
    name = name.lower()
    model = model or os.getenv("GAK_MODEL") or DEFAULT_MODELS.get(name)
    if not model:
        raise ValueError(
            f"No model set for provider '{name}'. Pass --model or set GAK_MODEL "
            "to a current model name from your vendor's docs.")
    if name == "mock":
        return MockProvider(model=model, **kw)
    if name in ("anthropic", "claude"):
        return AnthropicProvider(model=model, **kw)
    if name in ("openai", "chatgpt", "openai-compatible"):
        return OpenAIProvider(model=model, **kw)
    if name in ("gemini", "google"):
        return GeminiProvider(model=model, **kw)
    raise ValueError(f"Unknown provider '{name}'. Use mock, anthropic, openai or gemini.")
