"""Knowledge base service for document processing and RAG."""
import json
import os
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
from decimal import Decimal

from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    Docx2txtLoader
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy.orm import Session

from app.core.ai_config import get_embeddings
from app.core.config import get_settings
from app.models.knowledge import (
    KnowledgeDocument, KnowledgeChunk, FAQItem, DocumentType, DocumentStatus
)
from app.repositories.knowledge_repository import KnowledgeRepository

settings = get_settings()


class DocumentProcessor:
    """Document processing utilities."""

    @staticmethod
    def detect_file_type(filename: str) -> Optional[DocumentType]:
        """Detect document type from filename extension."""
        ext = Path(filename).suffix.lower()
        type_map = {
            '.pdf': DocumentType.PDF,
            '.docx': DocumentType.DOCX,
            '.txt': DocumentType.TXT,
        }
        return type_map.get(ext)

    @staticmethod
    def get_loader(file_path: str, file_type: DocumentType):
        """Get appropriate document loader based on file type."""
        if file_type == DocumentType.PDF:
            return PyPDFLoader(file_path)
        elif file_type == DocumentType.DOCX:
            return Docx2txtLoader(file_path)
        elif file_type == DocumentType.TXT:
            return TextLoader(file_path, encoding='utf-8')
        else:
            raise ValueError(f"Unsupported file type: {file_type}")


class KnowledgeService:
    """Knowledge base business logic."""

    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    MAX_UPLOAD_SIZE_MB = 10

    def __init__(self, db: Session):
        self.db = db
        self.knowledge_repo = KnowledgeRepository(db)
        self.embeddings = get_embeddings()

    async def process_document_upload(
        self,
        company_id: int,
        file_content: bytes,
        filename: str
    ) -> Tuple[KnowledgeDocument, bool, str]:
        """Process document upload and create embedding chunks.

        Returns:
            Tuple of (document, success, message)
        """
        # Check file size
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > self.MAX_UPLOAD_SIZE_MB:
            return None, False, f"文件大小超過限制 ({self.MAX_UPLOAD_SIZE_MB}MB)"

        # Detect file type
        file_type = DocumentProcessor.detect_file_type(filename)
        if not file_type:
            return None, False, "不支援的檔案格式。請上傳 PDF、Word (DOCX) 或純文字檔案。"

        # Create document record
        document = KnowledgeDocument(
            company_id=company_id,
            title=Path(filename).stem,
            file_type=file_type,
            status=DocumentStatus.PROCESSING
        )
        document = self.knowledge_repo.create_document(document)

        try:
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_type.value.lower()}") as tmp:
                tmp.write(file_content)
                tmp_path = tmp.name

            # Load and process document
            loader = DocumentProcessor.get_loader(tmp_path, file_type)
            docs = loader.load()

            # Split into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.CHUNK_SIZE,
                chunk_overlap=self.CHUNK_OVERLAP,
                length_function=len,
            )
            chunks = text_splitter.split_documents(docs)

            # Process each chunk
            for idx, chunk in enumerate(chunks):
                # Generate embedding
                embedding_vector = self.embeddings.embed_query(chunk.page_content)

                # Create chunk record
                knowledge_chunk = KnowledgeChunk(
                    document_id=document.id,
                    company_id=company_id,
                    content=chunk.page_content,
                    embedding=json.dumps(embedding_vector),
                    chunk_index=idx
                )
                self.knowledge_repo.create_chunk(knowledge_chunk)

            # Update document status
            document.status = DocumentStatus.READY
            self.knowledge_repo.update_document(document)

            # Cleanup temp file
            os.unlink(tmp_path)

            return document, True, f"文件上傳成功，已建立 {len(chunks)} 個片段"

        except Exception as e:
            import traceback
            print(f"[知識庫上傳失敗] {filename}: {e}")
            traceback.print_exc()
            # Update document status to failed
            document.status = DocumentStatus.FAILED
            self.knowledge_repo.update_document(document)
            return document, False, f"文件處理失敗: {str(e)}"

    async def delete_document(self, document_id: int, company_id: int) -> bool:
        """Delete document and all its chunks."""
        document = self.knowledge_repo.get_document_by_id(document_id)
        if not document or document.company_id != company_id:
            return False

        self.knowledge_repo.delete_document(document)
        return True

    def create_faq(
        self,
        company_id: int,
        question: str,
        answer: str
    ) -> FAQItem:
        """Create FAQ with embedding."""
        # Generate embedding for question
        embedding_vector = self.embeddings.embed_query(question)

        faq = FAQItem(
            company_id=company_id,
            question=question,
            answer=answer,
            embedding=json.dumps(embedding_vector)
        )
        return self.knowledge_repo.create_faq(faq)

    def update_faq(
        self,
        faq_id: int,
        company_id: int,
        question: Optional[str] = None,
        answer: Optional[str] = None
    ) -> Optional[FAQItem]:
        """Update FAQ and regenerate embedding if question changed."""
        faq = self.knowledge_repo.get_faq_by_id(faq_id)
        if not faq or faq.company_id != company_id:
            return None

        if question:
            faq.question = question
            # Regenerate embedding
            faq.embedding = json.dumps(self.embeddings.embed_query(question))

        if answer:
            faq.answer = answer

        return self.knowledge_repo.update_faq(faq)

    def delete_faq(self, faq_id: int, company_id: int) -> bool:
        """Delete FAQ."""
        faq = self.knowledge_repo.get_faq_by_id(faq_id)
        if not faq or faq.company_id != company_id:
            return False

        self.knowledge_repo.delete_faq(faq)
        return True

    def search_similar(
        self,
        company_id: int,
        query: str,
        top_k: int = 5
    ) -> List[Tuple[str, str, float]]:
        """Search for similar content using vector similarity.

        Returns:
            List of (content, source_type, score) tuples
        """
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)

        results = []

        # Search FAQ items
        faqs = self.knowledge_repo.list_faqs_by_company(company_id)
        for faq in faqs:
            if faq.embedding:
                faq_embedding = json.loads(faq.embedding)
                similarity = self._cosine_similarity(query_embedding, faq_embedding)
                results.append((
                    f"Q: {faq.question}\nA: {faq.answer}",
                    "faq",
                    similarity
                ))

        # Search document chunks
        chunks = self.knowledge_repo.list_chunks_by_company(company_id)
        for chunk in chunks:
            if chunk.embedding:
                chunk_embedding = json.loads(chunk.embedding)
                similarity = self._cosine_similarity(query_embedding, chunk_embedding)
                results.append((
                    chunk.content,
                    chunk.document.title if chunk.document else "Unknown",
                    similarity
                ))

        # Sort by similarity and return top_k
        results.sort(key=lambda x: x[2], reverse=True)
        return results[:top_k]

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        import math

        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)