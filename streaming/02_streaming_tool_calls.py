
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
import os
from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL


@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气情况"""
    # 模拟天气数据
    weather_data = {
        "北京": "晴天，25°C，风力2级",
        "上海": "多云，22°C，风力3级",
        "广州": "雷阵雨，28°C，风力1级",
        "深圳": "晴天，27°C，风力2级",
    }
    return weather_data.get(city, f"暂无 {city} 的天气数据")


@tool
def get_time(city: str = "") -> str:
    """获取指定城市的当前时间"""
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if city:
        return f"{city} 当前时间: {now}"
    return f"当前时间: {now}"



tools = [get_weather, get_time]
tool_map = {t.name: t for t in tools}




def init_llm():
    """初始化 DeepSeek LLM，绑定工具"""
    # 使用环境变量或默认值

    llm = ChatOpenAI(
        model="deepseek-chat",  # 或 deepseek-reasoner
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0,
    )
    # 绑定工具
    return llm.bind_tools(tools)



class State(TypedDict):
    messages: Annotated[list[BaseMessage], add]



def agent_node(state: State, llm) -> dict:
    """Agent 节点：调用 LLM 决定下一步操作"""
    llm_with_tools = llm
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}


def tool_node(state: State) -> dict:
    """工具节点：执行 LLM 请求的工具调用"""
    last_msg = state["messages"][-1]
    results = []

    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        for tc in last_msg.tool_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            tool_call_id = tc["id"]

            if tool_name in tool_map:
                try:
                    result = tool_map[tool_name].invoke(tool_args)
                    results.append(
                        ToolMessage(
                            content=str(result),
                            tool_call_id=tool_call_id
                        )
                    )
                    print(f"  [tools] {tool_name}({tool_args}) -> {result}")
                except Exception as e:
                    results.append(
                        ToolMessage(
                            content=f"工具执行错误: {e}",
                            tool_call_id=tool_call_id
                        )
                    )
            else:
                results.append(
                    ToolMessage(
                        content=f"未知工具: {tool_name}",
                        tool_call_id=tool_call_id
                    )
                )

    return {"messages": results}


def should_use_tools(state: State) -> str:
    """条件边：判断是否需要调用工具"""
    last_msg = state["messages"][-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "tools"
    return "end"



def build_graph():
    """构建并编译图"""
    llm = init_llm()


    def agent_wrapper(state: State) -> dict:
        return agent_node(state, llm)

    graph = (
        StateGraph(State)
        .add_node("agent", agent_wrapper)
        .add_node("tools", tool_node)
        .add_edge(START, "agent")
        .add_conditional_edges("agent", should_use_tools, {"tools": "tools", "end": END})
        .add_edge("tools", "agent")
        .compile()
    )

    return graph



def main():
    graph = build_graph()

    # --- 示例 1: 天气查询 ---
    print("=" * 60)
    print("示例 1: 天气查询")
    print("=" * 60)
    print("\n--- updates 模式：追踪节点输出 ---")
    for chunk in graph.stream(
        {"messages": [HumanMessage(content="北京天气怎么样")]},
        stream_mode="updates"
    ):
        node_name = list(chunk.keys())[0]
        update = chunk[node_name]
        if node_name == "agent":
            msgs = update.get("messages", [])
            for msg in msgs:
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        print(f"  [agent] 调用工具: {tc['name']}({tc['args']})")
                elif msg.content:
                    print(f"  [agent] 回复: {msg.content}")
        elif node_name == "tools":
            msgs = update.get("messages", [])
            for msg in msgs:
                if isinstance(msg, ToolMessage):
                    print(f"  [tools] 结果: {msg.content}")

    print("\n" + "=" * 60)



    print("示例 2: 时间查询")
    print("=" * 60)
    print("\n--- updates 模式 ---")
    for chunk in graph.stream(
        {"messages": [HumanMessage(content="北京现在几点了")]},
        stream_mode="updates"
    ):
        node_name = list(chunk.keys())[0]
        update = chunk[node_name]
        if node_name == "agent":
            msgs = update.get("messages", [])
            for msg in msgs:
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        print(f"  [agent] 调用工具: {tc['name']}({tc['args']})")
                elif msg.content:
                    print(f"  [agent] 回复: {msg.content}")
        elif node_name == "tools":
            msgs = update.get("messages", [])
            for msg in msgs:
                if isinstance(msg, ToolMessage):
                    print(f"  [tools] 结果: {msg.content}")

    print("\n" + "=" * 60)



    print("示例 3: tasks 模式：监控任务开始/结束")
    print("=" * 60)
    for chunk in graph.stream(
        {"messages": [HumanMessage(content="上海天气怎么样")]},
        stream_mode="custom"
    ):
        name = chunk.get("name", "unknown")
        if "input" in chunk:
            print(f"  [start] 开始执行: {name}")
        elif "result" in chunk:
            error = chunk.get("error")
            if error:
                print(f"  [error] 错误: {name}, {error}")
            else:
                print(f"  [done] 完成: {name}")


if __name__ == "__main__":
    main()
