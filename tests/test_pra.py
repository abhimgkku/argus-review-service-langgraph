import pytest
from argus.adapters.fake_model import FakeModel
from argus.pra.__main__ import CONTEXT, DEMO, DemoModel
from argus.pra.loop import review


def test_seed():
    result = review(DemoModel(), DEMO)
    assert result["trace"] == ["perceive", "reason", "finish"]
    assert result["status"] == "completed"
    assert result["calls"] == 1


def test_feedback():
    result = review(DemoModel(), DEMO, CONTEXT, 2)
    assert result["trace"] == ["perceive", "reason", "read_context",
                               "perceive", "reason", "finish"]
    assert "promises None" in result["findings"][0]["issue"]
    assert result["calls"] == 2


def test_early_finish():
    model = FakeModel('{"action":"finish","findings":[]}')
    assert review(model, DEMO, CONTEXT, 2)["calls"] == 1


def test_repeated_read():
    model = FakeModel('{"action":"read_context"}')
    result = review(model, DEMO, CONTEXT, 2)
    assert result["status"] == "budget_exhausted"
    assert len(model.requests) == 2
    assert CONTEXT not in model.requests[0].user_prompt
    assert CONTEXT in model.requests[1].user_prompt


def test_no_context():
    model = FakeModel('{"action":"read_context"}')
    assert review(model, DEMO, "", 2)["status"] == "context_unavailable"


@pytest.mark.parametrize("reply", ["no", '{"action":"shell"}', '{"action":"finish"}'])
def test_reject(reply):
    assert review(FakeModel(reply), DEMO)["status"] == "invalid_response"


def test_invented_line():
    model = FakeModel('{"action":"finish","findings":[{"issue":"x","evidence":"fiction"}]}')
    assert review(model, DEMO)["status"] == "unsupported_evidence"


def test_empty_diff():
    with pytest.raises(ValueError):
        review(DemoModel(), "")
