from typing import TypedDict

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.types import StateSnapshot


class MyState(TypedDict):
    user_id: str
    message: str
    answer: str


def store_node(state:MyState,store:BaseStore)->dict:
    user_id = state["user_id"]
    message = state["message"]

    if "喜欢" in message:
        if "中文" in message:
            store.put(("preference",user_id),"language",{"value":"chinese"})
        elif  "英文" in message:
            store.put(("preference",user_id),"language",{"value":"english"})

    preferences = store.get(("preference",user_id),"language")
    if preferences:
        language = preferences.value["value"]
        return {"answer":"你的语音偏好是："+language}

    return {"answer": "请告诉我你的语言偏好"}


graph=(StateGraph(MyState)
       .add_node("store_node",store_node)
       .add_edge(START,"store_node")
       .add_edge("store_node",END)
       .compile(store=InMemoryStore())
       )



print(graph.invoke({"user_id":"user_001","message":"我喜欢中文"})["answer"])
print(graph.invoke({"user_id":"user_001","message":"查询偏好"})["answer"])
print(graph.invoke({"user_id":"user_002","message":"查询偏好"})["answer"])

