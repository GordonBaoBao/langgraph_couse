from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.redis import RedisSaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.store.redis import RedisStore
from langgraph.types import interrupt, Command
from langgraph_grpc_common import checkpointer
from langchain.chat_models import init_chat_model

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


class MyState(TypedDict):
    draft:str
    approved:bool



def node_A(state:MyState,runtime:Runtime)->dict:
    print("A start ")
    decision=interrupt({
        "question":"是否批准发布？",
        "draft":state["draft"],

    })
    print("node_A 执行了")
    return {"approved":bool(decision)}



def node_B(state:MyState,runtime:Runtime)->dict:
    if state["approved"]:
        print("已经发布")
    else:
        print("已经取消")

    print("node_B 执行了")
    return {}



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

    result_paused = graph.invoke({"draft":"发布今晚课程预告","approved":False},config1)
    print(result_paused)
    print(result_paused["__interrupt__"])

    print("*"*50)

    # result_done = graph.invoke(Command(resume=True),config1)
    # print(result_done)
    result_done = graph.invoke(Command(resume=False), config1)
    print(result_done)