import argparse
import json
from pathlib import Path
from argus.dependencies import create_language_model
from argus.domain.model import ModelRequest, ModelResponse
from argus.settings import Settings
from .loop import review

DEMO = """--- a/stats.py
+++ b/stats.py
@@ -1,4 +1,2 @@
 def average(values):
-    if not values:
-        return None
     return sum(values) / len(values)
"""
CONTEXT = "The public API accepts an empty list and must return None for it."


class DemoModel:
    """Scripted replies only for the built-in exercise."""
    def generate(self, request: ModelRequest) -> ModelResponse:
        data = json.loads(request.user_prompt)
        if "read_context" in request.system_prompt and not data["observation"]:
            return ModelResponse('{"action":"read_context"}', "demo")
        issue = "Removing the empty-list guard can cause division by zero."
        if data["observation"]:
            issue += " The API promises None for empty input."
        finding = {"evidence": "-    if not values:", "issue": issue}
        return ModelResponse(json.dumps({"action": "finish", "findings": [finding]}), "demo")


def main():
    parser = argparse.ArgumentParser(description="Review a small diff locally")
    parser.add_argument("--provider", choices=["fake", "ollama"])
    parser.add_argument("--calls", type=int, choices=[1, 2], default=1)
    parser.add_argument("--diff", type=Path)
    parser.add_argument("--context", type=Path)
    args = parser.parse_args()
    settings = Settings(**({"llm_provider": args.provider} if args.provider else {}))
    if args.context and not args.diff:
        parser.error("Supply --diff with --context")
    if args.diff and settings.llm_provider == "fake":
        parser.error("Use --provider ollama for your own diff")
    diff = args.diff.read_text(encoding="utf-8-sig") if args.diff else DEMO
    context = args.context.read_text(encoding="utf-8-sig") if args.context else (
        "" if args.diff else CONTEXT
    )
    model = DemoModel() if settings.llm_provider == "fake" else create_language_model(settings)
    try:
        result = review(model, diff, context, args.calls)
        print("Provider", settings.llm_provider)
        print(json.dumps({key: result[key] for key in (
            "trace", "status", "calls", "tokens", "latency_ms", "findings"
        )}, indent=2))
        return 0 if result["status"] == "completed" else 2
    finally:
        if hasattr(model, "close"):
            model.close()


if __name__ == "__main__":
    raise SystemExit(main())
