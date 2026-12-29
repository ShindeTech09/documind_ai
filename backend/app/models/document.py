from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base
class Document(Base):
    __tablename__ = 'documents'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    filename: Mapped[str] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(String(1000), default='upload')
    kind: Mapped[str] = mapped_column(String(30))
    size: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    status: Mapped[str] = mapped_column(String(30), default='completed')
    pages: Mapped[list[DocumentPage]] = relationship(back_populates='document', cascade='all, delete-orphan')
class DocumentPage(Base):
    __tablename__ = 'document_pages'
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), index=True)
    page_number: Mapped[int] = mapped_column(Integer)
    native_text: Mapped[str] = mapped_column(Text, default='')
    ocr_text: Mapped[str] = mapped_column(Text, default='')
    visual_text: Mapped[str] = mapped_column(Text, default='')
    text: Mapped[str] = mapped_column(Text, default='')
    ocr_performed: Mapped[bool] = mapped_column(Boolean, default=False)
    document: Mapped[Document] = relationship(back_populates='pages')


class DocumentChunk(Base):
    __tablename__ = 'document_chunks'
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), index=True)
    page_number: Mapped[int] = mapped_column(Integer)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[str] = mapped_column(Text)
