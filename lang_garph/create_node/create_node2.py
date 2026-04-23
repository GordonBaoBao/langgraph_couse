from typing import TypedDict

from langchain_core.runnables.config import RunnableConfig
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph


class MyState(TypedDict):
    message: str
    answer: str


def config_node(state:MyState,config:RunnableConfig)->dict:
    thread_id = config["configurable"]["thread_id"]
    user_id = config["configurable"]["user_id"]

    print(thread_id,user_id)

    return {"message": state["message"]+"****", "answer": state["answer"]}


graph=(StateGraph(MyState)
       .add_node("config",config_node)
       .add_edge(START,"config")
       .add_edge("config",END)
       .compile()
       )


config ={"configurable":{"thread_id":"thread_001","user_id":"user_001"}}

print(graph.invoke({"message":"hello","answer":"world"},config))

