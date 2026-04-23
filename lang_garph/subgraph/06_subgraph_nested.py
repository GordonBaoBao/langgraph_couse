from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime


class MyState(TypedDict):
    topic:str
    messages:Annotated[list[str],add]


def inner_process(state:MyState)->dict:
    print("inner_process")
    return {"messages":["inner_process"]}

inner_graph=(
StateGraph(MyState)
       .add_node("inner_process",inner_process)
       .add_edge(START,"inner_process")
       .add_edge("inner_process",END)
       .compile()
)



#############################
def sub_a(state:MyState)->dict:
    print("middlesub_a 执行了")
    return {"messages":["middle sub_a 执行了"]}

def sub_b(state:MyState)->dict:
    print("middle sub_b 执行了")
    return {"messages":["middle sub_b 执行了"]}


middle_graph=(StateGraph(MyState)
       .add_node("sub_a",sub_a)
        .add_node("inner",inner_graph)
       .add_node("sub_b",sub_b)
       .add_edge(START,"sub_a")
       .add_edge("sub_a","inner")
       .add_edge("inner","sub_b")
       .add_edge("sub_b",END)
       .compile()
       )

#####################

def node_A(state:MyState,runtime:Runtime)->dict:
    print("node_A 执行了")
    return {"messages": ["node_A 执行了"]}



def node_B(state:MyState,runtime:Runtime)->dict:
    print("node_B 执行了")
    return {"messages": ["node_B 执行了"]}

graph=(StateGraph(MyState)
       .add_node("node_A",node_A)
       .add_node("sub_graph",middle_graph)
       .add_node("node_B",node_B)
       .add_edge(START,"node_A")
       .add_edge("node_A","sub_graph")
       .add_edge("sub_graph","node_B")
       .add_edge("node_B",END)
       .compile()
       )


rtesult = graph.invoke({"messages":[],"topic":""})
print(rtesult)
