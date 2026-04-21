from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime



###############################################
class SubState(TypedDict):
    search_terms:str
    hits:Annotated[list[str],add]
    score:int



def search(state:SubState)->dict:
    print(f"[search] 搜索 {state['search_terms']}]")
    hits=[f"结果_{term}" for term in state['search_terms']]
    return {"hits":hits,"score":len(hits)*10}

def rank(state:SubState)->dict:
    print("rank 执行了")
    ranked = [f"[Rank_{term}]" for term in state['hits']]
    return {"hits": ranked}


sub_graph=(StateGraph(SubState)
       .add_node("search",search)
       .add_node("rank",rank)
       .add_edge(START,"search")
       .add_edge("search","rank")
       .add_edge("rank",END)
       .compile()
       )

##########################################################


class ParentState(TypedDict):
    query:str
    results:Annotated[list[str],add]
    summary:str

def parse_search(state:ParentState,runtime:Runtime)->dict:
    terms = state["query"].split()
    print(f"[parse_search] 解析：'{state['query']}' -> '{terms}'")

    return {"query": state["query"], "results": [f"搜索词{','.join(terms)}"]}



def run_serch(state:ParentState,runtime:Runtime)->dict:
    terms = state["query"].split()

    sub_input={
        "search_terms":terms,
        "hits":[],
        "score":0
    }
    sub_result = sub_graph.invoke(sub_input)
    print(f"[run_serch]  子图返回：{sub_result}")


    return {"results": sub_result['hits']}

def summarize(state:ParentState,runtime:Runtime)->dict:
    print("summarize 执行了")
    return {"summary": f"找到了{len(state['results'])}条结果：{','.join(state['results'])}"}


graph=(StateGraph(ParentState)
       .add_node("parse_search",parse_search)
       .add_node("run_serch",run_serch)
       .add_node("summarize",summarize)
       .add_edge(START,"parse_search")
       .add_edge("parse_search","run_serch")
       .add_edge("run_serch","summarize")
       .add_edge("summarize",END)
       .compile()
       )


rtesult = graph.invoke({"query":"python langarph 教程","results":[],"summary":""})
print(rtesult)
