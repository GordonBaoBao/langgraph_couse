from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime


class MyState(TypedDict):
    messages:Annotated[list[str],add]


def sub_a(state:MyState)->dict:

    return {"messages":["sub_a 执行了"]}

def sub_b(state:MyState)->dict:

    return {"messages":["sub_b 执行了"]}


sub_graph=(StateGraph(MyState)
       .add_node("sub_a",sub_a)
       .add_node("sub_b",sub_b)
       .add_edge(START,"sub_a")
       .add_edge("sub_a","sub_b")
       .add_edge("sub_b",END)
       .compile()
       )



def node_A(state:MyState,runtime:Runtime)->dict:

    return {"messages": ["node_A 执行了"]}



def node_B(state:MyState,runtime:Runtime)->dict:

    return {"messages": ["node_B 执行了"]}


graph=(StateGraph(MyState)
       .add_node("node_A",node_A)
       .add_node("sub_graph",sub_graph)
       .add_node("node_B",node_B)
       .add_edge(START,"node_A")
       .add_edge("node_A","sub_graph")
       .add_edge("sub_graph","node_B")
       .add_edge("node_B",END)
       .compile()
       )


for chunk in graph.stream({"messages":["开始"]},stream_mode="updates"):
    print(f"父图：{chunk}")

print("*"*50)


for chunk in graph.stream({"messages":["开始"]},stream_mode="updates",subgraphs=True):
    print(f"{chunk}")

print("*"*50)

for chunk in graph.stream({"messages":["开始"]},stream_mode="updates",subgraphs=True):
    node_info = chunk[0]
    data =chunk[1]
    node_name=list(data.keys())[0]
    if node_info:
        ns=node_info[0]
        print(f"[子图]{node_name} (namespace={ns}) {data} ")
    else:
        print(f"[父图]{node_name} {data}")