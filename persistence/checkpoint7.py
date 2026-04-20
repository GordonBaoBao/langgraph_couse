import os

import dotenv
from langgraph.checkpoint.serde.encrypted import EncryptedSerializer
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.runnables import RunnableConfig
from typing import Annotated
from typing_extensions import TypedDict
from operator import add

class State(TypedDict):
    foo: str
    bar: Annotated[list[str], add]

def node_a(state: State):


    return {"foo": "a", "bar": ["a"]}

def node_b(state: State):
    return {"foo": "b", "bar": ["b"]}


workflow = StateGraph(State)
workflow.add_node(node_a)
workflow.add_node(node_b)
workflow.add_edge(START, "node_a")
workflow.add_edge("node_a", "node_b")
workflow.add_edge("node_b", END)



checkpointer = InMemorySaver()
graph = workflow.compile(checkpointer=checkpointer)

config: RunnableConfig = {"configurable": {"thread_id": "1"}}
graph.invoke({"foo": "", "bar":[]}, config)

history = list(graph.get_state_history(config))

for i, chencpoint in enumerate(history):
    print(f"{i}: {chencpoint}")
print("*"*50)


chencpoint_for_update=history[0]
update_config=graph.update_state(chencpoint_for_update.config,{"foo":"m","bar":["m"]})
graph.invoke(None, update_config)
history = list(graph.get_state_history(config))
for i, chencpoint in enumerate(history):
    print(f"{i}: {chencpoint}")
print("*"*50)

chencpoint_for_fork=history[1]
for_config=graph.update_state(chencpoint_for_fork.config,{"foo":"n","bar":["n"]},as_node="__copy__")

graph.invoke(None, for_config)
history = list(graph.get_state_history(for_config))
for i, chencpoint in enumerate(history):
    print(f"{i}: {chencpoint}")
print("*"*50)


