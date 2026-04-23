
from langchain.chat_models import init_chat_model
from langchain_core.messages.utils import trim_messages, count_tokens_approximately
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.graph import MessagesState

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


def trim_state(state: MessagesState):

    trimmed = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=count_tokens_approximately,
        max_tokens=12800,
    )
    print(f"裁剪前消息数: {len(state['messages'])}")
    print(f"裁剪后消息数: {len(trimmed)}")
    return {"messages": trimmed}


def call_model(state: MessagesState):

   # print(f"消息: {state['messages']}")
    response = f"处理后：{state["messages"]}"

    # response = deepseek_model.invoke(state["messages"])
    return {"messages": response}



checkpoint=InMemorySaver()

graph=(StateGraph(MessagesState)
       .add_node("trim_state",trim_state)
       .add_node("call_model",call_model)
       .add_edge(START,"trim_state")
       .add_edge("trim_state","call_model")
       .add_edge("call_model",END)
       .compile(checkpointer=checkpoint)
       )


config = {"configurable": {"thread_id": "1"}}


messages = [
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息001",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息002",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息003",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息004",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息005",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息006",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息007",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息008",
        "我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息我是消息009",
    ]

for i, msg in enumerate(messages):
    print(f"\n--- 第 {i} 轮对话 ---")
    result = graph.invoke(
        {"messages": [{"role": "user", "content": msg}]},
        config
    )
    print(f"用户: {msg}")
    print(f"AI: {result['messages'][0].content[:100]}...")

