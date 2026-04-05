from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.services.llm_service import generate_outreach_email, summarize_resume


class WorkflowState(TypedDict, total=False):
    resume_text: str
    resume_summary: str
    recipient_email: str
    generated_email: str
    


async def _summarize_node(state: WorkflowState) -> WorkflowState:
    summary = await summarize_resume(state["resume_text"])
    return {"resume_summary": summary}


async def _generate_email_node(state: WorkflowState) -> WorkflowState:
    email = await generate_outreach_email(state["resume_summary"], state["recipient_email"])
    return {"generated_email": email}


def build_workflow():
    graph = StateGraph(WorkflowState)
    graph.add_node("summarize", _summarize_node)
    graph.add_node("generate_email", _generate_email_node)
    graph.set_entry_point("summarize")
    graph.add_edge("summarize", "generate_email")
    graph.add_edge("generate_email", END)
    return graph.compile()


async def summarize_resume_with_graph(resume_text: str) -> str:
    app = build_workflow()
    result = await app.ainvoke({"resume_text": resume_text, "recipient_email": "n/a"})
    return result["resume_summary"]


async def generate_email_with_graph(resume_summary: str, recipient_email: str) -> str:
    # Email generation can run independently once a summary exists.
    return await generate_outreach_email(resume_summary, recipient_email)
