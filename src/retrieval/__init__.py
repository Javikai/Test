"""
Phase 3: Retrieval Baseline

Implements document indexing and retrieval mechanisms for RAG.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class DocumentChunk:
    """Represents a chunk of a document for retrieval."""
    id: str
    document_id: str
    content: str
    metadata: Dict
    embedding: Optional[List[float]] = None
    created_at: str = ""


@dataclass
class RetrievalResult:
    """Result from a retrieval query."""
    chunk_id: str
    document_id: str
    content: str
    score: float
    metadata: Dict


class SimpleTokenizer:
    """Simple text tokenizer for document processing."""
    
    @staticmethod
    def tokenize(text: str) -> List[str]:
        """Tokenize text into words."""
        return re.findall(r'\b\w+\b', text.lower())
    
    @staticmethod
    def split_into_chunks(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('.')
                if last_period > chunk_size // 2:
                    chunk = chunk[:last_period + 1]
                    end = start + last_period + 1
            
            chunks.append(chunk.strip())
            start = end - overlap
        
        return chunks


class BM25Retriever:
    """
    Simple BM25-style keyword retrieval implementation.
    
    Provides baseline retrieval without requiring external dependencies.
    In production, this would be replaced with vector search (e.g., FAISS, Pinecone).
    """
    
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1  # Term frequency saturation parameter
        self.b = b    # Length normalization parameter
        self.documents: Dict[str, str] = {}
        self.doc_lengths: Dict[str, int] = {}
        self.avg_doc_length: float = 0.0
        self.idf: Dict[str, float] = {}
        self.term_freq: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.total_docs: int = 0
    
    def add_document(self, doc_id: str, content: str):
        """Add a document to the index."""
        self.documents[doc_id] = content
        tokens = SimpleTokenizer.tokenize(content)
        self.doc_lengths[doc_id] = len(tokens)
        
        # Update term frequencies
        for token in set(tokens):
            self.term_freq[token][doc_id] += 1
        
        self.total_docs = len(self.documents)
        self._update_avg_doc_length()
        self._update_idf()
    
    def _update_avg_doc_length(self):
        """Update average document length."""
        if self.doc_lengths:
            self.avg_doc_length = sum(self.doc_lengths.values()) / len(self.doc_lengths)
    
    def _update_idf(self):
        """Update inverse document frequency scores."""
        import math
        for token, doc_counts in self.term_freq.items():
            n_docs_with_token = len(doc_counts)
            self.idf[token] = math.log(
                (self.total_docs - n_docs_with_token + 0.5) / (n_docs_with_token + 0.5) + 1
            )
    
    def score_query(self, query: str, doc_id: str) -> float:
        """Calculate BM25 score for a query against a document."""
        import math
        
        tokens = SimpleTokenizer.tokenize(query)
        doc_tokens = SimpleTokenizer.tokenize(self.documents.get(doc_id, ""))
        
        if not doc_tokens:
            return 0.0
        
        score = 0.0
        doc_length = self.doc_lengths.get(doc_id, 0)
        
        # Calculate term frequency in document
        tf = defaultdict(int)
        for token in doc_tokens:
            tf[token] += 1
        
        for token in tokens:
            if token in self.idf:
                term_freq = tf.get(token, 0)
                idf_score = self.idf[token]
                
                # BM25 formula
                numerator = term_freq * (self.k1 + 1)
                denominator = term_freq + self.k1 * (
                    1 - self.b + self.b * (doc_length / self.avg_doc_length)
                )
                
                score += idf_score * (numerator / denominator) if denominator > 0 else 0
        
        return score
    
    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """Search for documents matching the query."""
        scores = []
        
        for doc_id in self.documents:
            score = self.score_query(query, doc_id)
            if score > 0:
                scores.append((doc_id, score))
        
        # Sort by score descending
        scores.sort(key=lambda x: x[1], reverse=True)
        
        return scores[:top_k]


class ChunkIndexer:
    """
    Manages document chunking and indexing for retrieval.
    
    Features:
    - Configurable chunk sizes
    - Metadata preservation
    - Multiple retrieval backends
    """
    
    def __init__(self, data_dir: str = "data/cache", chunk_size: int = 500, chunk_overlap: int = 50):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.data_dir / "chunk_index.json"
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        self.chunks: Dict[str, DocumentChunk] = {}
        self.document_to_chunks: Dict[str, List[str]] = defaultdict(list)
        self.retriever = BM25Retriever()
        
        self._load_index()
    
    def _load_index(self):
        """Load chunk index from disk."""
        if self.index_file.exists():
            with open(self.index_file, 'r') as f:
                data = json.load(f)
                for chunk_data in data.get("chunks", []):
                    chunk = DocumentChunk(**chunk_data)
                    self.chunks[chunk.id] = chunk
                    self.document_to_chunks[chunk.document_id].append(chunk.id)
                    
                    # Add to retriever
                    self.retriever.add_document(chunk.id, chunk.content)
            
            print(f"Loaded {len(self.chunks)} chunks from index")
    
    def _save_index(self):
        """Save chunk index to disk."""
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "chunks": [asdict(chunk) for chunk in self.chunks.values()],
            "document_mapping": dict(self.document_to_chunks)
        }
        with open(self.index_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _generate_chunk_id(self, document_id: str, index: int) -> str:
        """Generate unique chunk ID."""
        return f"{document_id}_chunk_{index}"
    
    def index_document(self, document_id: str, content: str, metadata: Optional[Dict] = None) -> List[str]:
        """
        Index a document by splitting it into chunks.
        
        Args:
            document_id: Unique identifier for the document
            content: Document text content
            metadata: Optional metadata to preserve
            
        Returns:
            List of chunk IDs created
        """
        chunks = SimpleTokenizer.split_into_chunks(
            content, 
            self.chunk_size, 
            self.chunk_overlap
        )
        
        chunk_ids = []
        created_at = datetime.utcnow().isoformat()
        
        for i, chunk_content in enumerate(chunks):
            chunk_id = self._generate_chunk_id(document_id, i)
            
            chunk = DocumentChunk(
                id=chunk_id,
                document_id=document_id,
                content=chunk_content,
                metadata=metadata or {},
                created_at=created_at
            )
            
            self.chunks[chunk_id] = chunk
            self.document_to_chunks[document_id].append(chunk_id)
            self.retriever.add_document(chunk_id, chunk_content)
            
            chunk_ids.append(chunk_id)
        
        self._save_index()
        print(f"Indexed {len(chunk_ids)} chunks from document {document_id}")
        return chunk_ids
    
    def index_documents(self, documents: List[Dict]) -> int:
        """
        Index multiple documents.
        
        Args:
            documents: List of dicts with 'id', 'content', and optional 'metadata'
            
        Returns:
            Total number of chunks created
        """
        total_chunks = 0
        
        for doc in documents:
            doc_id = doc.get('id', f"doc_{total_chunks}")
            content = doc.get('content', '')
            metadata = doc.get('metadata', {})
            
            chunk_ids = self.index_document(doc_id, content, metadata)
            total_chunks += len(chunk_ids)
        
        return total_chunks
    
    def retrieve(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Search query text
            top_k: Number of results to return
            
        Returns:
            List of RetrievalResult objects
        """
        search_results = self.retriever.search(query, top_k * 2)  # Get more for filtering
        
        results = []
        for chunk_id, score in search_results:
            if chunk_id in self.chunks:
                chunk = self.chunks[chunk_id]
                result = RetrievalResult(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    score=score,
                    metadata=chunk.metadata
                )
                results.append(result)
        
        return results[:top_k]
    
    def get_chunk(self, chunk_id: str) -> Optional[DocumentChunk]:
        """Retrieve a specific chunk by ID."""
        return self.chunks.get(chunk_id)
    
    def get_document_chunks(self, document_id: str) -> List[DocumentChunk]:
        """Get all chunks for a document."""
        chunk_ids = self.document_to_chunks.get(document_id, [])
        return [self.chunks[cid] for cid in chunk_ids if cid in self.chunks]
    
    def get_statistics(self) -> Dict:
        """Get indexing statistics."""
        unique_docs = len(self.document_to_chunks)
        total_chunks = len(self.chunks)
        
        return {
            "total_documents": unique_docs,
            "total_chunks": total_chunks,
            "avg_chunks_per_doc": total_chunks / unique_docs if unique_docs > 0 else 0,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "index_file": str(self.index_file)
        }
    
    def clear_index(self):
        """Clear the entire index."""
        self.chunks.clear()
        self.document_to_chunks.clear()
        self.retriever = BM25Retriever()
        self._save_index()
        print("Index cleared")


class RetrievalService:
    """
    High-level retrieval service combining multiple strategies.
    
    Provides unified interface for document retrieval with:
    - Keyword-based search (BM25)
    - Future: Vector similarity search
    - Future: Hybrid retrieval
    """
    
    def __init__(self, indexer: Optional[ChunkIndexer] = None):
        self.indexer = indexer or ChunkIndexer()
    
    def ingest_from_corpus(self, contracts: List[Dict], precedents: List[Dict]) -> Dict:
        """
        Ingest documents from corpus generator output.
        
        Args:
            contracts: List of contract documents
            precedents: List of legal precedents
            
        Returns:
            Statistics about ingested documents
        """
        documents = []
        
        # Process contracts
        for contract in contracts:
            doc = {
                "id": contract.get("id", ""),
                "content": contract.get("content", ""),
                "metadata": {
                    "type": "contract",
                    "contract_type": contract.get("contract_type"),
                    "parties": contract.get("parties"),
                    "jurisdiction": contract.get("jurisdiction")
                }
            }
            documents.append(doc)
        
        # Process precedents
        for precedent in precedents:
            # Generate precedent content if not present
            content = precedent.get("content", "")
            if not content:
                content = f"""Case: {precedent.get('case_name')}
Court: {precedent.get('court')}
Summary: {precedent.get('summary')}
Holdings: {', '.join(precedent.get('key_holdings', []))}"""
            
            doc = {
                "id": precedent.get("id", ""),
                "content": content,
                "metadata": {
                    "type": "precedent",
                    "case_name": precedent.get("case_name"),
                    "court": precedent.get("court"),
                    "tags": precedent.get("relevance_tags")
                }
            }
            documents.append(doc)
        
        total_chunks = self.indexer.index_documents(documents)
        
        return {
            "documents_ingested": len(documents),
            "contracts": len(contracts),
            "precedents": len(precedents),
            "total_chunks_created": total_chunks
        }
    
    def search(self, query: str, top_k: int = 5, filter_metadata: Optional[Dict] = None) -> List[RetrievalResult]:
        """
        Search for relevant documents.
        
        Args:
            query: Search query
            top_k: Number of results
            filter_metadata: Optional metadata filters
            
        Returns:
            List of retrieval results
        """
        results = self.indexer.retrieve(query, top_k * 2)  # Get extra for filtering
        
        # Apply metadata filters if specified
        if filter_metadata:
            filtered_results = []
            for result in results:
                match = True
                for key, value in filter_metadata.items():
                    if result.metadata.get(key) != value:
                        match = False
                        break
                if match:
                    filtered_results.append(result)
            results = filtered_results
        
        return results[:top_k]
    
    def get_context_for_generation(self, query: str, max_tokens: int = 2000) -> str:
        """
        Retrieve and format context for answer generation.
        
        Args:
            query: User query
            max_tokens: Maximum context length
            
        Returns:
            Formatted context string
        """
        results = self.search(query, top_k=5)
        
        if not results:
            return "No relevant documents found."
        
        context_parts = []
        current_length = 0
        
        for result in results:
            source_type = result.metadata.get("type", "document")
            source_info = ""
            
            if source_type == "contract":
                source_info = f"Contract: {result.metadata.get('contract_type', 'Unknown')} | Parties: {result.metadata.get('parties', [])}"
            elif source_type == "precedent":
                source_info = f"Case: {result.metadata.get('case_name', 'Unknown')} | Court: {result.metadata.get('court', 'Unknown')}"
            
            context_part = f"[Source: {source_info}]\n{result.content}\n"
            
            if current_length + len(context_part) > max_tokens:
                break
            
            context_parts.append(context_part)
            current_length += len(context_part)
        
        return "\n---\n".join(context_parts)
    
    def get_statistics(self) -> Dict:
        """Get retrieval service statistics."""
        return self.indexer.get_statistics()


if __name__ == "__main__":
    # Example usage
    service = RetrievalService()
    
    # Sample documents
    sample_docs = [
        {
            "id": "doc_1",
            "content": "This service agreement establishes terms between Acme Corp and TechStart Inc. Payment is due within 30 days.",
            "metadata": {"type": "contract", "contract_type": "Service Agreement"}
        },
        {
            "id": "doc_2",
            "content": "In Smith v. Technology Corp, the court held that contract terms must be clear and unambiguous.",
            "metadata": {"type": "precedent", "case_name": "Smith v. Technology Corp"}
        }
    ]
    
    # Index documents
    service.indexer.index_documents(sample_docs)
    
    # Search
    results = service.search("payment terms contract")
    
    print(f"\nSearch Results:")
    for r in results:
        print(f"Score: {r.score:.4f} - {r.content[:100]}...")
    
    print(f"\nStatistics: {service.get_statistics()}")
