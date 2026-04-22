from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command

class SubState(TypedDict):
    query: str
    temp_result: str
    error: bool


def sub_process(state:SubState)->dict:
    print(f"sub_a 执行了,处理 {state['query']}")
    if "retry" in state['query']:
        print(f"[sub_a] 需要重试，返回父图并路由到 retry_handel")
        return Command(
            update={"result":"子图处理失败，需要重试","need_retry":True},
            goto="retry_handel",
            graph=Command.PARENT
        )

    if "error" in state['query']:
        print(f"[sub_a] 出错，返回父图并路由到 error_handle")
        return Command(
            update={"result":"子图出错","error":True},
            goto="error_handle",
            graph=Command.PARENT
        )

    return {"temp_result":f"处理完成：{state['query']}"}

def sub_summary(state:SubState)->dict:
    print(f"sub_b 执行了,{state['temp_result']}")
    return {"temp_result": f"处理完成：{state['query']} (已经确认)"}


sub_graph=(StateGraph(SubState)
       .add_node("sub_process",sub_process)
       .add_node("sub_summary",sub_summary)
       .add_edge(START,"sub_process")
       .add_edge("sub_process","sub_summary")
       .add_edge("sub_summary",END)
       .compile()
       )




class ParentState(TypedDict):
    query:str
    result:str
    need_retry: bool

def run_subgraph(state:ParentState)->dict:
    print("run_subgraph........")
    result = sub_graph.invoke({
        "query":state["query"],
        "temp_result":"",
        "error":False
    })
    return {"result":result.get("temp_result")}


def retry_handel(state:ParentState,runtime:Runtime)->dict:
    print("retry_handel 执行了")

    new_query = state["query"].replace("retry","")

    result = sub_graph.invoke({
        "query": new_query,
        "temp_result": "",
        "error": False
    })

    return {"result": result.get("temp_result"),"need_retry":False}



def error_handle(state:ParentState,runtime:Runtime)->dict:
    print("error_handle 执行了")
    return {"messages": ["error_handle 执行了,有错误"]}




graph=(StateGraph(ParentState)
       .add_node("run_subgraph",run_subgraph)
       .add_node("retry_handel",retry_handel)
       .add_node("error_handle",error_handle)

       .add_edge(START,"run_subgraph")
       .add_edge("retry_handel",END)
       .add_edge("error_handle",END)

       .compile()
       )


print("正常执行")
rtesult = graph.invoke({"query":"正常查询","result":"","need_retry":False})
print(rtesult)
print("需要重试")
rtesult = graph.invoke({"query":"retry查询","result":"","need_retry":False})
print(rtesult)

print("错误处理")
rtesult = graph.invoke({"query":"error查询","result":"","need_retry":False})
print(rtesult)