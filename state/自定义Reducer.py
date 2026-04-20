from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph import StateGraph


def keep_max(old:int,new:int)->int:
    if old is None :
        return new
    if new is None :
        return old
    return max(new,old)


def keep_mix(old: int, new: int) -> int:
    print("keep_mix我被调用了" ,old, new)
    if old is None:
        return new
    if new is None:
        return old
    return min(new, old)



def merge_dicts(old:dict, new:dict) -> dict:
    return {**old, **new}

def append_unique(old:list, new:list) -> list:
    result =old.copy()

    for item in new:
        if item not in result:
            result.append(item)
    return result



class State(TypedDict):
    max_score:Annotated[int|None,keep_max]
    min_score: Annotated[int|None, keep_mix]
    config:Annotated[dict,merge_dicts]
    unique_tags:Annotated[list[str],append_unique]


def update(state:State) -> dict:
    print("***update我被调用了***")
    print(state["max_score"], state["min_score"], state["config"], state["unique_tags"])

    return {"max_score": 90,
            "min_score": 80,
            "config": {"language":"zh"},
            "unique_tags": ["python","langgraph"]
            }
def update_again(state:State) -> dict:
    print("***update_again我被调用了***")
    print(state["max_score"], state["min_score"], state["config"], state["unique_tags"])
    return {"max_score": 95,
            "min_score": 100,
            "config": {"language1":"en"},
            "unique_tags": ["python","ai"]
            }


graph=(StateGraph(State)
       .add_node("node_a",update)
       .add_node("node_b",update_again)
       .add_edge(START,"node_a")
       .add_edge("node_a","node_b")
       .add_edge("node_b",END)
       .compile()
       )

print(graph.invoke({"max_score": None,
            "min_score": None,
            "config": {},
            "unique_tags": []
            }))