import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from server.core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    doc_type = Column(String(100))               # pdf, web_page, article, regulation
    source_url = Column(Text)                    # Original URL
    minio_path = Column(Text)                    # Path in MinIO object storage
    raw_file_path = Column(Text)                 # Path to raw file on disk
    processed_file_path = Column(Text)           # Path to processed MD on disk

    # Metadata
    author = Column(String(255))
    published_at = Column(DateTime(timezone=True))
    language = Column(String(10), default="vi")
    tags = Column(ARRAY(Text))

    # Processing status
    processing_status = Column(String(50), default="pending")  # pending, processing, done, failed
    chunk_count = Column(Integer)

    # ChromaDB reference
    chroma_collection = Column(String(255))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_indexed_at = Column(DateTime(timezone=True))

    agent = relationship("Agent", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"))
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    chunk_metadata = Column(JSONB)                     # page, section, position info
    chroma_id = Column(String(255))              # ChromaDB vector ID
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    document = relationship("Document", back_populates="chunks")
