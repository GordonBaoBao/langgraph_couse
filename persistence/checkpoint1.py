from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph_grpc_common import checkpointer
from langchain.chat_models import init_chat_model

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


class MyState(TypedDict):
    message: Annotated[list[str],add]

def basic_node(state:MyState)->dict:
    result = deepseek_model.invoke(state["message"])
    return {"message":[result]}


checkpointer=InMemorySaver()

graph=(StateGraph(MyState)
       .add_node("basic",basic_node)
       .add_edge(START,"basic")
       .add_edge("basic",END)
       .compile(checkpointer=checkpointer)
       )

config1={"configurable":{"thread_id":"thread_001"}}
print(graph.invoke({"message":["我叫张三"]},config1))
print("*"*50)
print(graph.invoke({"message":["我的名字什么"]},config1))

print("*"*50)

config2={"configurable":{"thread_id":"thread_002"}}
print(graph.invoke({"message":["我的名字什么"]},config2))