from operator import add
from typing import TypedDict, Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.redis import RedisSaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph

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

RedisSaver.from_conn_string

import CustomSaver
with CustomSaver.MySQLSaver.from_conn_string("host=localhost;port=3306;user=root;password=123456;db=langgraph") as checkpointer:
    checkpointer.setup()


    #checkpointer=InMemorySaver()

    graph=(StateGraph(MyState)
           .add_node("basic",basic_node)
           .add_edge(START,"basic")
           .add_edge("basic",END)
           .compile(checkpointer=checkpointer)
           )

    config1={"configurable":{"thread_id":"thread_001"}}
    #
    result1 = graph.invoke({"message":["写一首春天的诗"]},config1)
    print(f"result1: {result1["message"][-1]}")

    result2 = graph.invoke({"message":["美国首都在哪"]},config1)
    print(f"result2: {result2["message"][-1]}")

    result3 = graph.invoke({"message":["我叫张三"]},config1)
    print(f"result3: {result3["message"][-1]}")

    print("*"*50)

    history = list(graph.get_state_history(config1))

    for i,chencpoint in enumerate(history):
        print(f"{i}: {chencpoint.config["configurable"]["checkpoint_id"]}")


    print("*"*50)
    #从最新的checkpoint恢复执行
    past_checkpoint=history[0]
    result4 = graph.invoke({"message":["我叫什么"]},past_checkpoint.config)
    print(f"result4: {result4}")


    print("*"*50)
    #从历史当中恢复执行
    past_checkpoint_id=history[-3].config["configurable"]["checkpoint_id"]

    config_with_checkpoint={"configurable":{
        "thread_id":"thread_001",
        "checkpoint_id":past_checkpoint_id
        }
    }

    result5 = graph.invoke({"message":["我叫什么"]},config_with_checkpoint)
    print(f"result5: {result5}")

    print("*"*50)
    #修改状态执行

    checkpoint_for_update=history[-2]
    update_config = graph.update_state(checkpoint_for_update.config,{"message":["1+1等于几"]})
    result6 = graph.invoke(None,update_config)
    print(f"result6: {result6}")



