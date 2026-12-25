from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from argus.domain.model import LanguageModel
from .steps import State, act, initial, perceive, reason


def build_graph(model: LanguageModel):
    def decide(state: State) -> State:
        return reason(state, model)

    def next_step(state: State) -> str:
        return "perceive" if state["status"] == "running" else END

    graph = StateGraph(State)
    graph.add_node("perceive", perceive)
    graph.add_node("reason", decide)
    graph.add_node("act", act)
    graph.add_edge(START, "perceive")
    graph.add_edge("perceive", "reason")
    graph.add_edge("reason", "act")
    graph.add_conditional_edges("act", next_step, ["perceive", END])
    return graph.compile()


def review(model: LanguageModel, diff: str, context: str = "", limit: int = 1) -> State:
    state = initial(diff, context, limit)
    with tracing_context(enabled=False):
        return build_graph(model).invoke(state, config={"recursion_limit": 10})
