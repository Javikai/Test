"""
Phase 0: Repository and License Intake

Handles ingestion of license files, legal documents, and repository metadata.
"""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class LicenseDocument:
    """Represents an ingested license document."""
    id: str
    filename: str
    content: str
    hash: str
    license_type: str
    ingested_at: str
    metadata: Dict


@dataclass
class RepositoryMetadata:
    """Represents repository metadata for intake tracking."""
    repo_name: str
    repo_url: Optional[str]
    total_files: int
    license_files: List[str]
    ingested_at: str


class LicenseIntake:
    """
    Handles the intake of license files and legal documents.
    
    Features:
    - File hashing for deduplication
    - License type detection
    - Metadata extraction
    - Audit trail creation
    """
    
    def __init__(self, data_dir: str = "data/licenses"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.data_dir / "license_index.json"
        self.index = self._load_index()
    
    def _load_index(self) -> Dict:
        """Load or initialize the license index."""
        if self.index_file.exists():
            with open(self.index_file, 'r') as f:
                return json.load(f)
        return {"documents": [], "repositories": []}
    
    def _save_index(self):
        """Persist the license index to disk."""
        with open(self.index_file, 'w') as f:
            json.dump(self.index, f, indent=2)
    
    def _compute_hash(self, content: str) -> str:
        """Compute SHA-256 hash of content for deduplication."""
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _detect_license_type(self, content: str, filename: str) -> str:
        """Detect license type from content or filename."""
        content_lower = content.lower()
        filename_lower = filename.lower()
        
        # Check common license patterns
        license_patterns = {
            "MIT": ["mit license", "permission is hereby granted"],
            "Apache-2.0": ["apache license", "version 2.0"],
            "GPL-3.0": ["gnu general public license", "version 3"],
            "BSD-3-Clause": ["bsd 3-clause", "redistribution and use"],
            "ISC": ["isc license"],
            "Proprietary": ["proprietary", "all rights reserved"],
        }
        
        for license_type, patterns in license_patterns.items():
            if any(pattern in content_lower for pattern in patterns):
                return license_type
        
        # Fallback to filename hints
        if "mit" in filename_lower:
            return "MIT"
        elif "apache" in filename_lower:
            return "Apache-2.0"
        elif "gpl" in filename_lower:
            return "GPL-3.0"
        elif "bsd" in filename_lower:
            return "BSD-3-Clause"
        
        return "Unknown"
    
    def ingest_file(self, filepath: str, metadata: Optional[Dict] = None) -> LicenseDocument:
        """
        Ingest a single license file.
        
        Args:
            filepath: Path to the license file
            metadata: Optional additional metadata
            
        Returns:
            LicenseDocument object
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        content = path.read_text()
        doc_hash = self._compute_hash(content)
        
        # Check for duplicates
        for doc in self.index.get("documents", []):
            if doc["hash"] == doc_hash:
                print(f"Duplicate detected: {filepath} (ID: {doc['id']})")
                return LicenseDocument(**doc)
        
        # Create new document
        doc_id = f"lic_{doc_hash[:12]}"
        license_type = self._detect_license_type(content, path.name)
        ingested_at = datetime.utcnow().isoformat()
        
        doc = LicenseDocument(
            id=doc_id,
            filename=path.name,
            content=content,
            hash=doc_hash,
            license_type=license_type,
            ingested_at=ingested_at,
            metadata=metadata or {}
        )
        
        # Add to index
        self.index.setdefault("documents", []).append(asdict(doc))
        self._save_index()
        
        print(f"Ingested: {path.name} -> {doc_id} ({license_type})")
        return doc
    
    def ingest_directory(self, dirpath: str, pattern: str = "*.txt") -> List[LicenseDocument]:
        """
        Ingest all license files from a directory.
        
        Args:
            dirpath: Path to directory containing license files
            pattern: Glob pattern for matching files
            
        Returns:
            List of ingested LicenseDocument objects
        """
        path = Path(dirpath)
        if not path.is_dir():
            raise NotADirectoryError(f"Not a directory: {dirpath}")
        
        documents = []
        for filepath in path.glob(pattern):
            try:
                doc = self.ingest_file(str(filepath))
                documents.append(doc)
            except Exception as e:
                print(f"Error ingesting {filepath}: {e}")
        
        return documents
    
    def register_repository(self, repo_name: str, repo_url: Optional[str] = None,
                           license_files: Optional[List[str]] = None) -> RepositoryMetadata:
        """
        Register a repository for tracking.
        
        Args:
            repo_name: Name of the repository
            repo_url: Optional repository URL
            license_files: List of license file IDs associated with this repo
            
        Returns:
            RepositoryMetadata object
        """
        ingested_at = datetime.utcnow().isoformat()
        
        repo_meta = RepositoryMetadata(
            repo_name=repo_name,
            repo_url=repo_url,
            total_files=0,  # To be updated by connector
            license_files=license_files or [],
            ingested_at=ingested_at
        )
        
        self.index.setdefault("repositories", []).append(asdict(repo_meta))
        self._save_index()
        
        print(f"Registered repository: {repo_name}")
        return repo_meta
    
    def get_document(self, doc_id: str) -> Optional[LicenseDocument]:
        """Retrieve a document by ID."""
        for doc in self.index.get("documents", []):
            if doc["id"] == doc_id:
                return LicenseDocument(**doc)
        return None
    
    def search_by_license_type(self, license_type: str) -> List[LicenseDocument]:
        """Search for documents by license type."""
        return [
            LicenseDocument(**doc)
            for doc in self.index.get("documents", [])
            if doc["license_type"] == license_type
        ]
    
    def get_statistics(self) -> Dict:
        """Get intake statistics."""
        docs = self.index.get("documents", [])
        repos = self.index.get("repositories", [])
        
        license_counts = {}
        for doc in docs:
            lt = doc["license_type"]
            license_counts[lt] = license_counts.get(lt, 0) + 1
        
        return {
            "total_documents": len(docs),
            "total_repositories": len(repos),
            "license_distribution": license_counts,
            "index_file": str(self.index_file)
        }


if __name__ == "__main__":
    # Example usage
    intake = LicenseIntake()
    print("License Intake System Initialized")
    print(f"Statistics: {intake.get_statistics()}")
