from time import perf_counter
import httpx
from openai import OpenAI
from argus.domain.model import ModelRequest, ModelResponse
from argus.settings import Settings


class OpenAICompatibleModel:
    """Use the SDK exclusively with the local Ollama endpoint."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = OpenAI(
            base_url="http://127.0.0.1:11434/v1",
            api_key="ollama",
            max_retries=0,
            timeout=settings.llm_timeout,
            http_client=httpx.Client(trust_env=False, follow_redirects=False),
        )

    def generate(self, request: ModelRequest) -> ModelResponse:
        start = perf_counter()
        result = self.client.chat.completions.create(
            model=self.settings.llm_model,
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
        )
        if not result.choices or result.choices[0].finish_reason != "stop":
            raise ValueError("Incomplete completion")
        usage = result.usage
        return ModelResponse(
            result.choices[0].message.content or "", result.model,
            usage.prompt_tokens if usage else 0,
            usage.completion_tokens if usage else 0,
            round((perf_counter() - start) * 1000, 2),
        )

    def close(self):
        self.client.close()
