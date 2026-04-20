from typing import TypedDict

from langchain_core.runnables.base import RunnableLambda
from langchain_core.runnables.passthrough import RunnablePassthrough
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph


class MyState(TypedDict):
    message: str
    answer: str
    processed:bool

def format_output(text:str)->str:
    return f"[Processed] {text}"


runnable_node = RunnablePassthrough.assign(answer=lambda x:format_output(x["message"])) | RunnableLambda(lambda x:{**x,"processed":True})



graph=(StateGraph(MyState)
       .add_node("runnable_node",runnable_node)
       .add_edge(START,"runnable_node")
       .add_edge("runnable_node",END)
       .compile()
       )


print(graph.invoke({"message":"Hello","answer":"","processed":True}))
