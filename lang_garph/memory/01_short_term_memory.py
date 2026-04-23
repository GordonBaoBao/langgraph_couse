"""
短期记忆：最基础的对话记忆
演示：用 Annotated[list, add] 让消息在状态中累积
"""
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


# 关键：messages 使用 Annotated[list, add]，新消息会追加到列表
class State(TypedDict):
    messages: Annotated[list[str], add]


def chatbot(state: State) -> dict:
    last_msg = state["messages"][-1]
    print(f"  [chatbot] 收到: {last_msg}")
    print(f"  [chatbot] 历史消息数: {len(state['messages'])}")
    return {"messages": [f"回复: 收到「{last_msg}」"]}


# 编译时传入 checkpointer
checkpointer = InMemorySaver()

graph = (
    StateGraph(State)
    .add_node("chatbot", chatbot)
    .add_edge(START, "chatbot")
    .add_edge("chatbot", END)
    .compile(checkpointer=checkpointer)
)

config = {"configurable": {"thread_id": "conversation-1"}}

# 第一次对话
print("=== 第一轮对话 ===")
result = graph.invoke({"messages": ["你好"]}, config)
print(f"状态: {result}\n")

# 第二次对话（记住第一轮的内容）
print("=== 第二轮对话 ===")
result = graph.invoke({"messages": ["我叫张三"]}, config)
print(f"状态: {result}\n")

# 第三次对话
print("=== 第三轮对话 ===")
result = graph.invoke({"messages": ["我叫什么名字？"]}, config)
print(f"状态: {result}")
