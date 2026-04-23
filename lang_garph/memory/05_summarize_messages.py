
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, MessagesState, START




from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


model_summarize = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)

checkpointer = InMemorySaver()



def manual_summarize(state: MessagesState):

    from langchain_core.messages import SystemMessage, HumanMessage

    messages = state["messages"]
    if len(messages) > 6:
        # 如果消息太多，创建一个摘要
        # 只保留用户消息，避免连续的 assistant 消息问题
        user_messages = [msg for msg in messages[:6] if msg.type == "human"]
        if not user_messages:
            user_messages = messages[:6]
        
        summary_prompt = SystemMessage(
            content="请总结以下对话的要点，用简洁的语言："
        )
        summary = model_summarize.invoke([summary_prompt] + user_messages)
        print(f"\n[自动摘要]: {summary.content}")

        # 返回摘要作为上下文，并保留最后几条消息
        # 将摘要添加为用户消息，这样模型能记住之前的对话
        summary_msg = HumanMessage(content=f"[之前的对话摘要: {summary.content}]")
        return {"messages": [summary_msg] + messages[-3:]}
    return {"messages": messages}

def call_model(state: MessagesState):
    response = model.invoke(state["messages"])
    return {"messages": response}

# 构建手动摘要图
builder = StateGraph(MessagesState)
builder.add_node("summarize", manual_summarize)
builder.add_node("call_model", call_model)
builder.add_edge(START, "summarize")
builder.add_edge("summarize", "call_model")

graph = builder.compile(checkpointer=checkpointer)

print("\n使用手动摘要节点测试:")
print("-" * 50)

config = {"configurable": {"thread_id": "manual"}}

messages = [
    "I like Python programming.",
    "I also enjoy machine learning.",
    "My favorite ML framework is PyTorch.",
    "I have a GPU at home.",
    "I trained a model last week.",
    "The model achieved 95% accuracy.",
    "What are my interests?",
]

for i, msg in enumerate(messages, 1):
    print(f"--- 第 {i} 轮 ---")
    result = graph.invoke(
        {"messages": [{"role": "user", "content": msg}]},
        config
    )
    print(f"用户: {msg}")
    print(f"AI: {result['messages'][-1].content[:80]}...")

