from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph import StateGraph


class State(TypedDict):
    messages: Annotated[list[str],add]

    total: Annotated[int,add]

    log: Annotated[str,add]


def add_message(state:State)->str:
    return {
        "messages":["新消息"],
        "total":10,
        "log":"\n处理中......"
    }


def add_another(state:State)->str:
    return {
        "messages":["另一条消息"],
        "total":5,
        "log":"\n完成"
    }


graph=(StateGraph(State)
       .add_node("node_a",add_message)
       .add_node("node_b",add_another)

       .add_edge(START,"node_a")
       .add_edge("node_a","node_b")
       .add_edge("node_b",END)
       .compile()
       )

print(graph.invoke({"messages":[],"total":0,"log":"开始"}))