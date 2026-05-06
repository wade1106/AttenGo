"""FAQ/RAG query node for LangGraph.

This node handles knowledge base queries using RAG (Retrieval-Augmented Generation).
"""
from typing import Dict, Any

from app.ai.graph.state import AgentState
from app.services.knowledge_service import KnowledgeService
from app.core.ai_config import get_llm
from sqlalchemy.orm import Session
from app.core.database import SessionLocal


def faq_node(state: AgentState) -> Dict[str, Any]:
    """Handle FAQ/knowledge base queries using RAG.

    This node searches the knowledge base and generates an answer using LLM.
    """
    company_id = state["company_id"]
    query = state.get("message", "")

    # Create a database session
    db = SessionLocal()
    try:
        knowledge_service = KnowledgeService(db)

        # Search for similar content
        results = knowledge_service.search_similar(
            company_id=company_id,
            query=query,
            top_k=5
        )

        # Check if we have relevant information
        SIMILARITY_THRESHOLD = 0.5
        relevant_results = [
            (content, source, score)
            for content, source, score in results
            if score > SIMILARITY_THRESHOLD
        ]

        if not relevant_results:
            return {
                "response": "找不到相關資訊，請聯絡管理者或換個方式提問。",
                "context": {**state.get("context", {}), "has_relevant_info": False}
            }

        # Prepare context for LLM
        context_parts = []
        sources = []
        for content, source, score in relevant_results:
            context_parts.append(f"[{source}]\n{content}")
            sources.append(source)

        context = "\n\n".join(context_parts)

        # Generate answer using LLM
        try:
            llm = get_llm().with_retry(stop_after_attempt=2)

            prompt = f"""Based on the following information, answer the user's question.
If the information is not sufficient to answer the question, say so.

Context:
{context}

User Question: {query}

Please provide a helpful answer based only on the information provided above.
Answer in the same language as the question (Traditional Chinese if the question is in Chinese).
Keep the answer concise and friendly."""

            answer = llm.invoke(prompt).content

            # Add source attribution
            unique_sources = list(set(sources))
            source_text = " | ".join([f"📄 {s}" for s in unique_sources if s != "faq"])
            if source_text:
                answer += f"\n\n來源: {source_text}"

            return {
                "response": answer,
                "context": {
                    **state.get("context", {}),
                    "has_relevant_info": True,
                    "sources": unique_sources
                }
            }

        except Exception as e:
            print(f"Error generating RAG answer: {e}")
            return {
                "response": "抱歉，處理查詢時發生錯誤，請稍後再試。",
                "context": {**state.get("context", {}), "error": str(e)}
            }

    finally:
        db.close()