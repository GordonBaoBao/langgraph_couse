from typing import TypedDict


from langgraph.constants import START, END
from langgraph.graph.state import StateGraph

from langgraph.types import StreamWriter
from tenacity import sleep


class MyState(TypedDict):
    user_id: str
    message: str
    answer: str


def stream_writer_node(state:MyState,writer:StreamWriter)->dict:
    writer({"type":"progress","data":"开始处理"})
    sleep(1)
    writer({"type":"progress","data":"分析消息"})
    sleep(1)
    writer({"type":"progress","data":"工具调用"})
    sleep(1)
    writer({"type":"progress","data":"信息合并"})
    sleep(1)
    writer({"type":"progress","data":"图像处理"})
    sleep(1)
    writer({"type":"progress","data":"生成回复"})
    sleep(1)
    writer({"type":"progress","data":"结束"})


    return {"answer": "处理完毕"}


graph=(StateGraph(MyState)
       .add_node("stream_writer_node",stream_writer_node)
       .add_edge(START,"stream_writer_node")
       .add_edge("stream_writer_node",END)
       .compile()
       )



for chunk in graph.stream({"message":"你好"},stream_mode=["updates","debug","custom"]):
    print(chunk)

