from typing import TypedDict

from anyio.lowlevel import checkpoint
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

from langgraph.types import StreamWriter
from tenacity import sleep


class MyState(TypedDict):
    user_id: str
    message: str
    answer: str


def stream_writer_node(state:MyState,runtime:Runtime)->dict:

    user_id =state["user_id"]


    thread_id = runtime.execution_info.thread_id if runtime.execution_info else None
    checkpoint_id =runtime.execution_info.checkpoint_id if runtime.execution_info else None

    message = state["message"]

    print(user_id,thread_id,checkpoint_id)

    store=runtime.store

    if "喜欢" in message:
        if "中文" in message:
            store.put(("preference", user_id), "language", {"value": "chinese"})
        elif "英文" in message:
            store.put(("preference", user_id), "language", {"value": "english"})

    preferences = store.get(("preference", user_id), "language")
    if preferences:
        language = preferences.value["value"]
        return {"answer": "你的语音偏好是：" + language}

    return {"answer": "请告诉我你的语言偏好"}




graph=(StateGraph(MyState)
       .add_node("stream_writer_node",stream_writer_node)
       .add_edge(START,"stream_writer_node")
       .add_edge("stream_writer_node",END)
       .compile(store=InMemoryStore(),checkpointer=InMemorySaver())
       )


config={"configurable":{"thread_id":"thread_id_001"}}



print(graph.invoke({"user_id":"user_001","message":"我喜欢中文"},config)["answer"])
print(graph.invoke({"user_id":"user_001","message":"查询偏好"},config)["answer"])

config1={"configurable":{"thread_id":"thread_id_001"}}
print(graph.invoke({"user_id":"user_002","message":"查询偏好"},config1)["answer"])

