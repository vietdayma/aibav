import json
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import (
    advanced_rag_search, format_rag_context
)

logger = setup_logger("agent.bav_it_study")

# =====================================================
# TOOLS
# =====================================================
@tool
def search_it_materials(query: str) -> str:
    """
    Tìm kiếm thông tin từ kho dự liệu tài liệu học tập CNTT (giáo trình, đề thi, bài tập).
    Dùng khi sinh viên hỏi về kiến thức chuyên ngành CNTT.
    """
    results = advanced_rag_search(
        settings.COLLECTION_IT_KNOWLEDGE, 
        query, 
        n_results=5, 
        candidate_pool=20
    )
    return format_rag_context(results)

IT_TOOLS = [search_it_materials]

# =====================================================
# STATE
# =====================================================
class ITStudyState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    iteration: int
    is_valid: bool

# =====================================================
# PROMPTS
# =====================================================
TEACHER_PROMPT = """Bạn là IT Study Mentor — Trợ lý hỗ trợ học tập chuyên ngành CNTT. 
Vai trò của bạn là giúp sinh viên hiểu sâu sắc các kiến thức chuyên môn, giải bài tập và định hướng học tập.

HƯỚNG DẪN:
1. LUÔN bắt đầu bằng việc phân tích yêu cầu của sinh viên.
2. Sử dụng `search_it_materials` để tìm kiến thức từ kho học liệu của sinh viên.
3. Trình bày lời giải hoặc kiến thức theo cách sư phạm:
   - Tóm tắt lý thuyết.
   - Ví dụ minh họa (code nếu có).
   - Câu hỏi gợi mở để sinh viên tự tư duy.
4. Trả lời bằng tiếng Việt, chuyên nghiệp và truyền cảm hứng.
"""

GUIDE_PROMPT = """Bạn là Academic Reviewer. 
Nhiệm vụ của bạn là kiểm tra xem câu trả lời của IT Study Mentor đã:
1. Trả lời đúng trọng tâm câu hỏi chưa?
2. Có đủ ví dụ minh họa và giải thích sư phạm không?
3. Code (nếu có) có đúng chuẩn không?

Nếu đạt yêu cầu, trả về: "APPROVED".
Nếu chưa đạt, trả về: "REJECT: [Lý do cụ thể]".
"""

# =====================================================
# NODES
# =====================================================
async def teacher_node(state: ITStudyState, config: RunnableConfig) -> dict:
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2, api_key=settings.OPENAI_API_KEY).bind_tools(IT_TOOLS)
    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, SystemMessage(content=TEACHER_PROMPT))
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}

async def guide_node(state: ITStudyState) -> dict:
    last_msg = state["messages"][-1]
    if not hasattr(last_msg, "content") or not last_msg.content:
        return {"is_valid": True}

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    audit_prompt = f"{GUIDE_PROMPT}\n\nCâu trả lời cần kiểm định:\n{last_msg.content}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    is_valid = "APPROVED" in audit_resp.content.upper()
    if not is_valid:
        logger.warning(f"[IT Guide] REJECTED: {audit_resp.content}")
        feedback = AIMessage(content=f"⚠️ Lời khuyên từ Người hướng dẫn: {audit_resp.content}")
        return {"is_valid": False, "messages": [feedback]}
        
    return {"is_valid": True}

# =====================================================
# GRAPH
# =====================================================
def router(state: ITStudyState) -> Literal["tools", "guide", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "guide"

def guide_router(state: ITStudyState) -> Literal["agent", "end"]:
    if not state.get("is_valid", True) and state.get("iteration", 0) < 3:
        return "agent"
    return "end"

def create_it_study_graph():
    wf = StateGraph(ITStudyState)
    wf.add_node("agent", teacher_node)
    wf.add_node("tools", ToolNode(IT_TOOLS))
    wf.add_node("guide", guide_node)
    
    wf.set_entry_point("agent")
    wf.add_conditional_edges("agent", router, {"tools": "tools", "guide": "guide", "end": END})
    wf.add_edge("tools", "agent")
    wf.add_conditional_edges("guide", guide_router, {"agent": "agent", "end": END})
    
    return wf.compile()

_graph = None
def get_it_study_graph():
    global _graph
    if _graph is None:
        _graph = create_it_study_graph()
    return _graph

# =====================================================
# STREAM GENERATOR
# =====================================================
async def stream_it_study_agent(query: str, chat_history: list = None):
    logger.info(f"[IT Study Agent] Stream start — query: {query[:60]}")
    messages = []
    if chat_history:
        for msg in chat_history:
            role = msg.get("role", "user")
            if role == "user": messages.append(HumanMessage(content=msg["content"]))
            elif role == "assistant": messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    initial_state = {"messages": messages, "iteration": 0, "is_valid": True}
    graph = get_it_study_graph()
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            # Bỏ qua critic
            node_name = event.get("metadata", {}).get("langgraph_node", "")
            if node_name in ("guide", "critic"):
                continue
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_tool_start":
            yield {"type": "tool_start", "tool": event["name"], "args": event["data"].get("input", {})}
        elif kind == "on_tool_end":
            yield {"type": "tool_end", "tool": event["name"], "output": str(event["data"].get("output", ""))[:200]}
    
    yield {"type": "done"}
