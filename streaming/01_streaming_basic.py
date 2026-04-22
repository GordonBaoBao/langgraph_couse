
from typing import TypedDict

from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph
from langgraph.types import StreamWriter


from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
        "deepseek:deepseek-reasoner",
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL
    )
class MyState(TypedDict):
    value: int
    result: str


def basic_node(state:MyState,writer:StreamWriter)->dict:
    writer({"progress":"开始催你","stpe":1})
    result= state["value"] *2
    result_llm = deepseek_model.invoke("写一首春天的诗")

    writer({"progress":"计算完成","stpe":2,"result":result})
    return {"value":result, "result": f"结果是{result}","result-llm": result_llm}


checkpointer=InMemorySaver()

graph=(StateGraph(MyState)
       .add_node("basic",basic_node)
       .add_edge(START,"basic")
       .add_edge("basic",END)
       .compile(checkpointer=checkpointer)
       )


config={"configurable":{"thread_id":"thread_id_001"}}

#for chunk in graph.stream({"value":100,"result":""},config,stream_mode=["updates","custom","values","messages","checkpoints","tasks","debug"]):
for chunk in graph.stream({"value":100,"result":""},config,stream_mode=["updates","custom","values","tasks","debug"]):

    mode,date=chunk
    print(f"{mode},{date}")


