import operator
from typing import TypedDict, List, Annotated, Literal

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, ToolMessage, AnyMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.constants import START, END
from langgraph.graph import StateGraph

from tool.env_utils import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

deepseek_model = init_chat_model(
    "deepseek:deepseek-reasoner",
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL
)


@tool
def add(a:int,b:int)->int:
    """ 实现两个整数的加和运算

    Args:
        a: 第一个整数参数
        b: 第二个整数参数
    """

    print("我正在被调用该：a={}, b={}".format(a, b))
    return a+b


tools = [add]

tools_by_name={ tool.name:tool for tool in tools }

deepseek_model_with_tool = deepseek_model.bind_tools(tools)



def llm_node(state:dict):
    result = deepseek_model_with_tool.invoke([SystemMessage(content="你是一个利用工具帮助用户完成任务的助手")] + state["messages"])

    return {"messages":[result]}


def llm_node_1(state:dict):
    result = deepseek_model_with_tool.invoke( state["messages"])

    return {"messages":[result]}

def tool_node(state:dict):
    result = []
    for tool_call in state["messages"][-1].tool_calls:
        tool=tools_by_name[tool_call["name"]]
        tool_result = tool.invoke(tool_call["args"])
        result.append(ToolMessage(content=tool_result,tool_call_id=tool_call["id"]))
    return {"messages":result}

class MessagesState(TypedDict):
    messages: Annotated[List[AnyMessage],operator.add]


def edge_confition(state:MessagesState)->Literal["tool_node", END]:
    messages=state["messages"][-1]
    if messages.tool_calls:
        return "tool_node"

    return END





state_graph = StateGraph(MessagesState)

state_graph.add_node("llm_node",llm_node)
state_graph.add_node("tool_node",tool_node)
state_graph.add_node("llm_node_1",llm_node_1)



state_graph.add_edge(START,"llm_node")
state_graph.add_conditional_edges("llm_node",edge_confition,["tool_node",END])
state_graph.add_edge("tool_node","llm_node_1")
state_graph.add_edge("llm_node_1",END)



agent = state_graph.compile()

from IPython.display import Image,display

display(Image(agent.get_graph(xray=True).draw_mermaid_png()))

#print(agent.invoke({"messages":[HumanMessage(content="3加5等于多少")]}))

r = agent.invoke({"messages":[HumanMessage(content="3加5等于多少")]})

for message in r["messages"]:
    print(message)


