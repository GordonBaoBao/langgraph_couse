from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime


class SubState(TypedDict):
    topic:str
    messages:Annotated[list[str],add]
    sub_only:str


def sub_a(state:SubState)->dict:
    print(f"sub_a 执行了,topic='{state['topic']}',messages='{state['messages']}'")
    #print(f"{state['parent_only']}")  错误
    topic = f"{state['topic']} _topic_sub_a"
    return {"messages":["sub_a 执行了"],"topic":topic,"sub_only":"子图独有"}

def sub_b(state:SubState)->dict:
    print("sub_b 执行了")
    topic=f"{state['topic']} _topic_sub_b"
    return {"messages":["sub_b 执行了"],"topic":topic,"sub_only":"子图独有1"}


sub_graph=(StateGraph(SubState)
       .add_node("sub_a",sub_a)
       .add_node("sub_b",sub_b)
       .add_edge(START,"sub_a")
       .add_edge("sub_a","sub_b")
       .add_edge("sub_b",END)
       .compile()
       )

class ParentState(TypedDict):
    topic:str
    messages:Annotated[list[str],add]
    parent_only:str

def node_A(state:ParentState,runtime:Runtime)->dict:
    print("node_A 执行了")
    return {"topic":"AI编程","messages": ["父图开始"],"parent_only":"父图独有"}



def node_B(state:ParentState,runtime:Runtime)->dict:
    print("node_B 执行了")
    ##print(f"{state['sub_only']}") 错误
    return {"messages": ["父图开始"], "parent_only": "父图独有1"}




graph=(StateGraph(ParentState)
       .add_node("node_A",node_A)
       .add_node("sub_graph",sub_graph)
       .add_node("node_B",node_B)
       .add_edge(START,"node_A")
       .add_edge("node_A","sub_graph")
       .add_edge("sub_graph","node_B")
       .add_edge("node_B",END)
       .compile()
       )


rtesult = graph.invoke({"messages":[],"topic":"","parent_only":""})
print(rtesult)
