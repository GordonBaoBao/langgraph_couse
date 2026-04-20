from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.store.redis import RedisStore
from langgraph_grpc_common import checkpointer
from langchain.chat_models import init_chat_model

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


class MyState(TypedDict):
    user_id:str
    message:str
    response:Annotated[list[str],add]


def basic_node(state:MyState,runtime:Runtime)->dict:
    user_id = state["user_id"]


    store = runtime.store

    language = store.get((user_id,"preferences"),"language")
    address = store.get((user_id,"facts"),"address")
    print("address:",address)

    store.put((user_id, "skill"), "code", {"language": "java", "type": "ai"})
    response = f"我会用{language.value.get("type")}的{language.value.get('language')}回复你"
    store.delete((user_id,"facts"),"address")
    return {"response":[response]}



def basic_node1(state:MyState,runtime:Runtime)->dict:
    user_id = state["user_id"]


    store = runtime.store

    language = store.get((user_id,"skill"),"code")

    address = store.get((user_id,"facts"),"address")
    print("address:",address)
    response = f"我会用{language.value.get("type")}和{language.value.get('language')}编程"

    return {"response":[response]}



with RedisStore.from_conn_string("redis://localhost:6379/0") as store:
    store.setup()

    graph=(StateGraph(MyState)
           .add_node("basic",basic_node)
           .add_node("basic1",basic_node1)
           .add_edge(START,"basic")
           .add_edge("basic","basic1")
           .add_edge("basic",END)
           .compile(store=store)
           )


    # store.put(("user_001","preferences"),"language",{"language":"中文回复","type":"简洁"})
    # store.put(("user_001","facts"),"address",{"city":"北京","type":"海定"})


    config1={"configurable":{"thread_id":"thread_001"}}
    print(graph.invoke({"user_id":"user_001"},config1))

    print("********************************************************************")
    config1={"configurable":{"thread_id":"thread_001"}}
    print(graph.invoke({"user_id":"user_001"},config1))