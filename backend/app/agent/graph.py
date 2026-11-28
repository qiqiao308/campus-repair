"""LangGraph 工作流装配（开发文档 §5.2）。

意图识别 → 条件路由 → 报修（提取 / 校验 / 追问 / 分类 / 建议 / 确认）
                    → 工单查询
                    → 知识问答
                    → 转人工
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import AgentNodes
from app.agent.state import AgentState


def build_graph(nodes: AgentNodes):
    graph = StateGraph(AgentState)

    graph.add_node("understand", nodes.understand)
    graph.add_node("extract", nodes.extract)
    graph.add_node("check", nodes.check)
    graph.add_node("ask", nodes.ask)
    graph.add_node("enrich", nodes.enrich)
    graph.add_node("confirm", nodes.confirm)
    graph.add_node("query", nodes.query)
    graph.add_node("knowledge", nodes.knowledge)
    graph.add_node("human", nodes.human)
    graph.add_node("greet", nodes.greet)

    graph.add_edge(START, "understand")
    graph.add_conditional_edges(
        "understand",
        nodes.route,
        {
            "repair": "extract",
            "query": "query",
            "knowledge": "knowledge",
            "human": "human",
            "greeting": "greet",
        },
    )
    graph.add_edge("extract", "check")
    graph.add_conditional_edges("check", nodes.after_check, {"ask": "ask", "enrich": "enrich"})
    graph.add_edge("enrich", "confirm")
    graph.add_edge("ask", END)
    graph.add_edge("confirm", END)
    graph.add_edge("query", END)
    graph.add_edge("knowledge", END)
    graph.add_edge("human", END)
    graph.add_edge("greet", END)
    return graph.compile()
