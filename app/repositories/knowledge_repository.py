"""Knowledge base repository."""
import json
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.knowledge import KnowledgeDocument, KnowledgeChunk, FAQItem, DocumentStatus


class KnowledgeRepository:
    """Knowledge base data access."""

    def __init__(self, db: Session):
        self.db = db

    # ============ Documents ============

    def get_document_by_id(self, document_id: int) -> Optional[KnowledgeDocument]:
        """Get document by ID."""
        return self.db.query(KnowledgeDocument).filter(
            KnowledgeDocument.id == document_id
        ).first()

    def list_documents_by_company(
        self,
        company_id: int,
        status: Optional[DocumentStatus] = None
    ) -> List[KnowledgeDocument]:
        """List documents for company."""
        query = self.db.query(KnowledgeDocument).filter(
            KnowledgeDocument.company_id == company_id
        )

        if status:
            query = query.filter(KnowledgeDocument.status == status)

        return query.order_by(desc(KnowledgeDocument.created_at)).all()

    def create_document(self, document: KnowledgeDocument) -> KnowledgeDocument:
        """Create new document."""
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def update_document(self, document: KnowledgeDocument) -> KnowledgeDocument:
        """Update document."""
        self.db.commit()
        self.db.refresh(document)
        return document

    def delete_document(self, document: KnowledgeDocument) -> None:
        """Delete document and all its chunks."""
        self.db.delete(document)
        self.db.commit()

    # ============ Chunks ============

    def create_chunk(self, chunk: KnowledgeChunk) -> KnowledgeChunk:
        """Create new chunk."""
        self.db.add(chunk)
        self.db.commit()
        self.db.refresh(chunk)
        return chunk

    def delete_chunks_by_document(self, document_id: int) -> None:
        """Delete all chunks for a document."""
        self.db.query(KnowledgeChunk).filter(
            KnowledgeChunk.document_id == document_id
        ).delete()
        self.db.commit()

    def list_chunks_by_company(self, company_id: int) -> List[KnowledgeChunk]:
        """List all chunks for company."""
        return self.db.query(KnowledgeChunk).filter(
            KnowledgeChunk.company_id == company_id
        ).all()

    # ============ FAQ ============

    def get_faq_by_id(self, faq_id: int) -> Optional[FAQItem]:
        """Get FAQ by ID."""
        return self.db.query(FAQItem).filter(
            FAQItem.id == faq_id
        ).first()

    def list_faqs_by_company(
        self,
        company_id: int,
        is_active: bool = True
    ) -> List[FAQItem]:
        """List FAQs for company."""
        return self.db.query(FAQItem).filter(
            FAQItem.company_id == company_id,
            FAQItem.is_active == is_active
        ).order_by(desc(FAQItem.created_at)).all()

    def create_faq(self, faq: FAQItem) -> FAQItem:
        """Create new FAQ."""
        self.db.add(faq)
        self.db.commit()
        self.db.refresh(faq)
        return faq

    def update_faq(self, faq: FAQItem) -> FAQItem:
        """Update FAQ."""
        self.db.commit()
        self.db.refresh(faq)
        return faq

    def delete_faq(self, faq: FAQItem) -> None:
        """Delete FAQ."""
        self.db.delete(faq)
        self.db.commit()