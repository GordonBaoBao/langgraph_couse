from typing import TypedDict

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph_grpc_common import checkpointer


class MyState(TypedDict):
    message: str
    answer: str


def basic_node(state:MyState)->dict:
    return {"message": state["message"]+"****", "answer": state["answer"]}


graph=(StateGraph(MyState)
       .add_node("basic",basic_node)
       .add_edge(START,"basic")
       .add_edge("basic",END)

       .compile(checkpointer=checkpointer)
       )


print(graph.invoke({"message":"hello","answer":"world"}))

