import json
import httpx
from argus.settings import Settings
from argus.dependencies import create_language_model
from argus.pra.loop import review
from argus.pra.__main__ import DEMO


def test_local_transport(monkeypatch):
    def send(self, request, **kwargs):
        assert str(request.url) == "http://127.0.0.1:11434/v1/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == "qwen2.5-coder:3b"
        return httpx.Response(200, request=request, json={
            "id": "test", "object": "chat.completion", "created": 1,
            "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": '{"action":"finish","findings":[]}'
            }}],
            "usage": {"prompt_tokens": 25, "completion_tokens": 12, "total_tokens": 37},
        })

    monkeypatch.setattr(httpx.Client, "send", send)
    model = create_language_model(Settings(llm_provider="ollama"))
    try:
        assert review(model, DEMO)["tokens"] == 37
    finally:
        model.close()
