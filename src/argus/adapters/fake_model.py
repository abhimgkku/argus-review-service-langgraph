from argus.domain.model import ModelRequest, ModelResponse


class FakeModel:
    def __init__(self, response: str = '{"action":"finish","findings":[]}'):
        self.response = response
        self.requests = []

    def generate(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        return ModelResponse(self.response, "fake")
