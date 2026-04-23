from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import END
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from langchain_core.messages import HumanMessage, AIMessage, RemoveMessage

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


checkpointer = InMemorySaver()

# 2. 定义节点函数
def call_model(state: MessagesState):

    #response = deepseek_model.invoke(state["messages"])
    return {}

def delete_first_two_messages(state: MessagesState):
    if len(state["messages"]) > 2:

        print(f"===>{state["messages"]}")

        messages_to_delete = [
            RemoveMessage(id=m.id) for m in state["messages"][:2]
        ]
        print(f"删除前两条消息，IDs: {[m.id for m in state['messages'][:2]]}")
        return {"messages": messages_to_delete}
    return {"messages": []}

def clear_all_messages(state: MessagesState):
    """清空所有消息"""
    print("清空所有消息")
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}



builder1 = StateGraph(MessagesState)
#builder1.add_node("delete", delete_first_two_messages)
builder1.add_node("delete", clear_all_messages)
builder1.add_node("call_model", call_model)
builder1.add_edge(START, "delete")
builder1.add_edge("delete", "call_model")
builder1.add_edge("call_model",END)

graph1 = builder1.compile(checkpointer=checkpointer)

config1 = {"configurable": {"thread_id": "1"}}

# 添加一些消息
r=graph1.invoke({"messages": [HumanMessage(content="消息1")]}, config1)
print(r)
r=graph1.invoke({"messages": [HumanMessage(content="消息2")]}, config1)
print(r)
r=graph1.invoke({"messages": [HumanMessage(content="消息3")]}, config1)
print(r)

r=graph1.invoke({"messages": [HumanMessage(content="消息4")]}, config1)
print(r)

r=graph1.invoke({"messages": [HumanMessage(content="消息5")]}, config1)
print(r)
