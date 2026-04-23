from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime

class MyState(TypedDict):
    count:int
    history:Annotated[list[str],add]


def sub_increment(state:MyState)->dict:
    print(f"[sub] count: {state['count']}->{state['count']+1}")
    return {"count":state['count']+1,"history":["sub_increment"]}



sub_graph=(StateGraph(MyState)
       .add_node("sub_increment",sub_increment)

       .add_edge(START,"sub_increment")
       .add_edge("sub_increment",END)
       .compile()
       )



def node_A(state:MyState,runtime:Runtime)->dict:
    print("node_A 执行了")
    return {"count":0,"history":["node_A"]}


checkpointer=InMemorySaver()

graph=(StateGraph(MyState)
       .add_node("node_A",node_A)
       .add_node("sub_graph",sub_graph)

       .add_edge(START,"node_A")
       .add_edge("node_A","sub_graph")

       .add_edge("sub_graph",END)
       .compile(checkpointer=checkpointer)
       )

# 父图的checkpoint 会自动传播给子图

config = {"configurable": {"thread_id": "thread_001"}}
rtesult = graph.invoke({"count":0,"history":[]},config)
print(rtesult)

print("*"*50)

history = list(graph.get_state_history(config))

for i,s in enumerate(history):
    print(f"{i}  step={s.metadata['step']}, next={str(s.next)},values{s.values}")

