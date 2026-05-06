"""Knowledge base schemas."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.knowledge import DocumentType, DocumentStatus


# ==================== Document Schemas ====================

class KnowledgeDocumentBase(BaseModel):
    """Base knowledge document schema."""
    title: str


class KnowledgeDocumentCreate(KnowledgeDocumentBase):
    """Create knowledge document schema."""
    pass


class KnowledgeDocumentResponse(KnowledgeDocumentBase):
    """Knowledge document response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    file_type: DocumentType
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime


class KnowledgeChunkResponse(BaseModel):
    """Knowledge chunk response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    content: str
    chunk_index: int
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    success: bool
    message: str
    document: Optional[KnowledgeDocumentResponse] = None


# ==================== FAQ Schemas ====================

class FAQItemBase(BaseModel):
    """Base FAQ item schema."""
    question: str
    answer: str


class FAQItemCreate(FAQItemBase):
    """Create FAQ item schema."""
    pass


class FAQItemUpdate(BaseModel):
    """Update FAQ item schema."""
    question: Optional[str] = None
    answer: Optional[str] = None
    is_active: Optional[bool] = None


class FAQItemResponse(FAQItemBase):
    """FAQ item response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ==================== RAG Query Schemas ====================

class RAGQueryRequest(BaseModel):
    """RAG query request."""
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)


class RAGSource(BaseModel):
    """RAG answer source."""
    type: str  # "document" or "faq"
    title: Optional[str] = None  # Document title or None for FAQ
    content: str
    similarity: float


class RAGQueryResponse(BaseModel):
    """RAG query response."""
    answer: str
    sources: List[RAGSource]
    has_relevant_info: bool