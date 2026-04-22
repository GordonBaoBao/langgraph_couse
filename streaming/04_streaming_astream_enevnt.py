import asyncio
from typing import TypedDict


from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.types import StreamWriter


class MyState(TypedDict):
    input: str
    output: str



def basic_node(state:MyState,writer:StreamWriter)->dict:
    writer({"type":"start","message":"开始处理"})

    result= f"处理结果{state["input"]}"

    writer({"type": "done", "message":result})

    return {"output":result}




graph=(StateGraph(MyState)
       .add_node("basic",basic_node)
       .add_edge(START,"basic")
       .add_edge("basic",END)
       .compile()
       )


for chunk in graph.stream({"input":"测试数据","output":""},stream_mode=["custom","updates"]):
    print(chunk)

print("*"*50)
async def demo_astream_events():

    async for event in  graph.astream_events({"input":"测试数据","output":""},version="v2"):
        kind =event["event"]
        name=event.get("name","")
        # print("kind==>"+kind)
        # print("name==>"+name)

        if kind == "on_chain_start":
            print(f"[start] {name}]")
        elif kind == "on_chain_end":
            print(f"[end] {name}]")
        elif kind == "on_chain_stream":
            chunk = event.get("data",{}).get("chunk",{})
            if chunk:
                print(f"[stream] {name}]")



asyncio.run(demo_astream_events())