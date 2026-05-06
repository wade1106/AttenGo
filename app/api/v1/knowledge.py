"""Knowledge base API endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_current_user
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeDocumentResponse, DocumentUploadResponse,
    FAQItemCreate, FAQItemResponse, FAQItemUpdate,
    RAGQueryRequest, RAGQueryResponse, RAGSource,
)
from app.repositories.knowledge_repository import KnowledgeRepository
from app.services.knowledge_service import KnowledgeService
from app.core.ai_config import get_llm

router = APIRouter()


# ============ Document Endpoints ============

@router.get("/documents", response_model=List[KnowledgeDocumentResponse])
def list_documents(
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List knowledge documents."""
    knowledge_repo = KnowledgeRepository(db)

    status_enum = None
    if status:
        from app.models.knowledge import DocumentStatus
        try:
            status_enum = DocumentStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status")

    documents = knowledge_repo.list_documents_by_company(
        current_user.company_id,
        status=status_enum
    )
    return documents


@router.post("/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Upload knowledge document (PDF, DOCX, TXT)."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    # Check file size (limit to 10MB)
    MAX_SIZE = 10 * 1024 * 1024  # 10MB
    content = await file.read()
    if len(content) > MAX_SIZE:
        return DocumentUploadResponse(
            success=False,
            message="文件大小超過 10MB 限制",
            document=None
        )

    knowledge_service = KnowledgeService(db)
    document, success, message = await knowledge_service.process_document_upload(
        company_id=current_user.company_id,
        file_content=content,
        filename=file.filename
    )

    return DocumentUploadResponse(
        success=success,
        message=message,
        document=KnowledgeDocumentResponse.model_validate(document) if document else None
    )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Delete knowledge document."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    knowledge_service = KnowledgeService(db)
    success = await knowledge_service.delete_document(
        document_id=document_id,
        company_id=current_user.company_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Document not found")

    return {"message": "Document deleted successfully"}


# ============ FAQ Endpoints ============

@router.get("/faqs", response_model=List[FAQItemResponse])
def list_faqs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List FAQ items."""
    knowledge_repo = KnowledgeRepository(db)
    faqs = knowledge_repo.list_faqs_by_company(current_user.company_id)
    return faqs


@router.post("/faqs", response_model=FAQItemResponse)
def create_faq(
    faq: FAQItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Create FAQ item."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    knowledge_service = KnowledgeService(db)
    new_faq = knowledge_service.create_faq(
        company_id=current_user.company_id,
        question=faq.question,
        answer=faq.answer
    )
    return new_faq


@router.put("/faqs/{faq_id}", response_model=FAQItemResponse)
def update_faq(
    faq_id: int,
    faq_update: FAQItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Update FAQ item."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    knowledge_service = KnowledgeService(db)
    updated_faq = knowledge_service.update_faq(
        faq_id=faq_id,
        company_id=current_user.company_id,
        question=faq_update.question,
        answer=faq_update.answer
    )

    if not updated_faq:
        raise HTTPException(status_code=404, detail="FAQ not found")

    return updated_faq


@router.delete("/faqs/{faq_id}")
def delete_faq(
    faq_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Delete FAQ item."""
    if current_user.role.value not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Admin or manager required")

    knowledge_service = KnowledgeService(db)
    success = knowledge_service.delete_faq(
        faq_id=faq_id,
        company_id=current_user.company_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="FAQ not found")

    return {"message": "FAQ deleted successfully"}


# ============ RAG Query Endpoint ============

@router.post("/query", response_model=RAGQueryResponse)
def query_knowledge(
    query: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Query knowledge base using RAG."""
    knowledge_service = KnowledgeService(db)

    # Search for similar content
    results = knowledge_service.search_similar(
        company_id=current_user.company_id,
        query=query.query,
        top_k=query.top_k
    )

    # Check if we have relevant information
    SIMILARITY_THRESHOLD = 0.5
    relevant_results = [(content, source, score) for content, source, score in results if score > SIMILARITY_THRESHOLD]

    if not relevant_results:
        return RAGQueryResponse(
            answer="找不到相關資訊，請聯絡管理者或換個方式提問。",
            sources=[],
            has_relevant_info=False
        )

    # Prepare context for LLM
    context_parts = []
    for content, source, score in relevant_results:
        context_parts.append(f"[{source}]\n{content}")

    context = "\n\n".join(context_parts)

    # Generate answer using LLM
    try:
        llm = get_llm().with_retry(stop_after_attempt=2)

        prompt = f"""Based on the following information, answer the user's question.
If the information is not sufficient to answer the question, say so.

Context:
{context}

User Question: {query.query}

Please provide a helpful answer based only on the information provided above.
Answer in the same language as the question (Traditional Chinese if the question is in Chinese)."""

        answer = llm.invoke(prompt).content

        # Prepare sources
        sources = [
            RAGSource(
                type="faq" if source == "faq" else "document",
                title=None if source == "faq" else source,
                content=content[:200] + "..." if len(content) > 200 else content,
                similarity=score
            )
            for content, source, score in relevant_results
        ]

        return RAGQueryResponse(
            answer=answer,
            sources=sources,
            has_relevant_info=True
        )

    except Exception as e:
        print(f"Error generating RAG answer: {e}")
        return RAGQueryResponse(
            answer="抱歉，處理查詢時發生錯誤，請稍後再試。",
            sources=[],
            has_relevant_info=False
        )