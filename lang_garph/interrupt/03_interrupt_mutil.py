from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.types import  Command, interrupt


class MyState(TypedDict):
    messages: Annotated[list[str],add]
    approved:bool


def research(state:MyState)->dict:
    results=["找资料1","找资料2","找资料3"]
    print("research执行了")
    return {"messages":[f"研究完成：{results}"]}
def review(state:MyState)->dict:
    print("review start")

    feeback= interrupt(
        {
            "action": "review",
            "draft": "research",
            "prompt": "请审核资料，是否通过？",
            "name": "research",
        }
    )

    print("review执行了1")


    return {"messages":["审核通过"],"approved":True,"feeback":feeback}

def publish(state:MyState)->dict:


    if state["approved"]:
        feeback1 = interrupt(
            {
                "action": "review1",
                "draft": "research1",
                "prompt": "请审核资料1，是否通过？",
                "name": "research1",
            }
        )

    print("publish执行了")
    return {"messages":["内容已经生"]}

checkpointer=InMemorySaver()

graph=(StateGraph(MyState)
       .add_node("research",research)
       .add_node("review",review)
       .add_node("publish",publish)
       .add_edge(START,"research")
       .add_edge("research","review")
       .add_edge("review","publish")
       .add_edge("publish",END)
       .compile(checkpointer=checkpointer)
       )


config={"configurable":{"thread_id":"thread_id_001"}}


for chunk in graph.stream({"messages":["开始"],"approved":False},config,stream_mode=["updates"]):
    print(f"{chunk}")

print("*"*50)
snapshot = graph.get_state(config)
print(snapshot.values)
print(snapshot.next)
print("*"*50)


for task in snapshot.tasks:
    if task.interrupts:
        for i in task.interrupts:
            print(f"中断：{i.value}")

            print(f"{i}")






result =graph.invoke(
    Command(
        resume="通过",
        update={"messages":["同意"]}
    ),config

)


result =graph.invoke(
    Command(
        resume="通过",
        update={"messages":["同意1"]}
    ),config

)

print(result)


