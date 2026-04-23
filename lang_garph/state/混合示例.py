from operator import add
from typing import TypedDict, Annotated

from langgraph.constants import START, END
from langgraph.graph import StateGraph


class AgentState(TypedDict):
    research_results:Annotated[list[str],add]
    analysis_results:Annotated[list[str],add]

    final_report:str

    topic:str


def research_agent(state:AgentState)->dict:
    topic = state["topic"]
    results = [
        f"研究点1：{topic}的背景",
        f"研究点2：{topic}的现状",
    ]

    return {"research_results":results}


def analysis_agent(state: AgentState) -> dict:
    research = state["research_results"]
    analysis = [ f"分析{f}"  for f in research]

    return {"analysis_results": analysis}


def write_agent(state: AgentState) -> dict:
    research = state["research_results"]
    analysis = state["analysis_results"]

    report ="研究报告：\n"
    report += "研究内容\n".join(research)
    report += "分析结论\n".join(analysis)

    return {"final_report": report}




graph=(StateGraph(AgentState)
       .add_node("research_agent",research_agent)
       .add_node("analysis_agent",analysis_agent)
       .add_node("write_agent",write_agent)

       .add_edge(START,"research_agent")
       .add_edge("research_agent","analysis_agent")
       .add_edge("analysis_agent","write_agent")
       .add_edge("write_agent",END)
       .compile()
       )

print(graph.invoke({"research_results":[],
                    "analysis_results":[],
                    "final_report":"",
                    "topic":"人工只能"
                    }))