from operator import add
from typing import TypedDict, Annotated

from anyio.lowlevel import checkpoint
from langgraph.constants import START, END
from langgraph.graph import StateGraph


class State(TypedDict):
    messages: Annotated[list[str],add] #append

def node_a(state:State)->dict:
    print(state["messages"])
    return {"messages":["张三"]}

def node_b(state:State)->dict:
    print(state["messages"])
    return {"messages": ["李四"]}



graph=(StateGraph(State)
       .add_node("node_a",node_a)
       .add_node("node_b",node_b)

       .add_edge(START,"node_a")
       .add_edge("node_a","node_b")
       .add_edge("node_b",END)
       .compile()
       )

print(graph.invoke({"messages":[]}))