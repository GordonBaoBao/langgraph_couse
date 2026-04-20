from typing import TypedDict

from langgraph.constants import START, END
from langgraph.graph import StateGraph


class State(TypedDict):
    name: str  #直接覆盖
    state: str

def node_a(state:State)->dict:
    print(state["name"])
    return {"name":"张三"}

def node_b(state:State)->dict:
    print(state["name"])
    return {"name":"李四"}


graph=(StateGraph(State)
       .add_node("node_a",node_a)
       .add_node("node_b",node_b)

       .add_edge(START,"node_a")
       .add_edge(START,"node_b")
       .add_edge("node_a",END)
       .add_edge("node_b",END)
       .compile()
       )

print(graph.invoke({"name":"初始","state":"active"}))