from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.redis import RedisSaver
from langgraph.constants import START, END
from langgraph.func import task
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

    message:Annotated[list[str],add]

attempt={"count":0}


@task
def fetch(url:str)->str:
    import requests
    print("Fetching from url {}".format(url))
    return requests.get(url,timeout=10).text[:80]

@task
def fetch1(url:str)->str:
    import requests
    print("Fetching111 from url {}".format(url))
    return requests.get(url,timeout=10).text[:80]


def node_A(state:MyState,runtime:Runtime)->dict:
    print("node_A 执行了")
    return {"message":["A 完成"]}



def node_B(state:MyState,runtime:Runtime)->dict:
    attempt["count"]+=1
    print(f"node_B 第{attempt['count']}次执行")

    fetch("https://www.baidu.com/")

    if attempt["count"]==1:
        raise  RuntimeError("运行失败了")

    fetch1("https://www.baidu.com/")
    return {"message": ["B 完成"]}



with RedisSaver.from_conn_string("redis://localhost:6379/0") as checkpointer:
    checkpointer.setup()

    graph=(StateGraph(MyState)
           .add_node("basic",node_A)
           .add_node("basic1",node_B)
           .add_edge(START,"basic")
           .add_edge("basic","basic1")
           .add_edge("basic",END)
           .compile(checkpointer=checkpointer)
           )


    config1={"configurable":{"thread_id":"thread_001"}}
    try:
        graph.invoke({"message":[]},config1)
    except RuntimeError as e:
        print("首次执行失败",e)

    print("*"*50)

    result = graph.invoke(None,config1)
    print(result)
