"""
Phase 2: Connector Layer

Handles connections to external data sources (GitHub, document stores, etc.)
"""

import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod


@dataclass
class DataSourceConfig:
    """Configuration for a data source connection."""
    id: str
    source_type: str
    name: str
    config: Dict
    created_at: str
    last_synced: Optional[str] = None


@dataclass
class SyncResult:
    """Result of a data synchronization operation."""
    source_id: str
    synced_at: str
    documents_added: int
    documents_updated: int
    documents_unchanged: int
    errors: List[str]


class BaseConnector(ABC):
    """Abstract base class for all data connectors."""
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to the data source."""
        pass
    
    @abstractmethod
    def fetch_documents(self) -> List[Dict]:
        """Fetch documents from the source."""
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """Test if the connection is working."""
        pass


class MockGitHubConnector(BaseConnector):
    """
    Mock connector simulating GitHub repository access.
    
    In production, this would use the GitHub API to fetch:
    - Repository metadata
    - License files
    - README files
    - Other documentation
    """
    
    def __init__(self, repo_name: str, token: Optional[str] = None):
        self.repo_name = repo_name
        self.token = token
        self.connected = False
        self.mock_files = self._generate_mock_files()
    
    def _generate_mock_files(self) -> List[Dict]:
        """Generate mock repository files for testing."""
        return [
            {
                "path": "LICENSE",
                "type": "license",
                "content": "MIT License\n\nCopyright (c) 2024\n\nPermission is hereby granted...",
                "size": 1024,
                "sha": hashlib.sha256(b"mock_license").hexdigest()[:12]
            },
            {
                "path": "README.md",
                "type": "documentation",
                "content": f"# {self.repo_name}\n\nThis is a sample repository...",
                "size": 2048,
                "sha": hashlib.sha256(b"mock_readme").hexdigest()[:12]
            },
            {
                "path": "docs/CONTRIBUTING.md",
                "type": "documentation",
                "content": "# Contributing Guidelines\n\nPlease follow these steps...",
                "size": 1536,
                "sha": hashlib.sha256(b"mock_contrib").hexdigest()[:12]
            },
            {
                "path": "src/main.py",
                "type": "source",
                "content": "# Main application file\n\ndef main():\n    pass",
                "size": 512,
                "sha": hashlib.sha256(b"mock_main").hexdigest()[:12]
            }
        ]
    
    def connect(self) -> bool:
        """Simulate connection to GitHub."""
        print(f"Connecting to GitHub repository: {self.repo_name}")
        self.connected = True
        return True
    
    def fetch_documents(self) -> List[Dict]:
        """Fetch mock documents from the repository."""
        if not self.connected:
            raise ConnectionError("Not connected to GitHub")
        
        documents = []
        for file_info in self.mock_files:
            doc = {
                "source": "github",
                "repo": self.repo_name,
                "path": file_info["path"],
                "type": file_info["type"],
                "content": file_info["content"],
                "size": file_info["size"],
                "hash": file_info["sha"],
                "fetched_at": datetime.utcnow().isoformat()
            }
            documents.append(doc)
        
        print(f"Fetched {len(documents)} documents from {self.repo_name}")
        return documents
    
    def test_connection(self) -> bool:
        """Test GitHub connection."""
        try:
            # Simulate API call
            return self.connect()
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False


class MockDocumentStoreConnector(BaseConnector):
    """
    Mock connector for document store systems.
    
    Simulates connections to systems like:
    - SharePoint
    - Google Drive
    - Confluence
    - Internal document management systems
    """
    
    def __init__(self, store_name: str, credentials: Optional[Dict] = None):
        self.store_name = store_name
        self.credentials = credentials or {}
        self.connected = False
        self.mock_documents = self._generate_mock_documents()
    
    def _generate_mock_documents(self) -> List[Dict]:
        """Generate mock documents for testing."""
        return [
            {
                "id": "DOC-001",
                "title": "Corporate Policy Manual",
                "type": "policy",
                "content": "This manual outlines corporate policies and procedures...",
                "metadata": {"department": "Legal", "version": "2.1"}
            },
            {
                "id": "DOC-002",
                "title": "Contract Template - Service Agreement",
                "type": "template",
                "content": "SERVICE AGREEMENT TEMPLATE\n\nThis agreement is made...",
                "metadata": {"department": "Legal", "version": "1.5"}
            },
            {
                "id": "DOC-003",
                "title": "Compliance Checklist 2024",
                "type": "checklist",
                "content": "Annual compliance verification checklist...",
                "metadata": {"department": "Compliance", "version": "3.0"}
            }
        ]
    
    def connect(self) -> bool:
        """Simulate connection to document store."""
        print(f"Connecting to document store: {self.store_name}")
        self.connected = True
        return True
    
    def fetch_documents(self) -> List[Dict]:
        """Fetch mock documents from the store."""
        if not self.connected:
            raise ConnectionError("Not connected to document store")
        
        documents = []
        for doc_info in self.mock_documents:
            doc = {
                "source": "document_store",
                "store": self.store_name,
                "id": doc_info["id"],
                "title": doc_info["title"],
                "type": doc_info["type"],
                "content": doc_info["content"],
                "metadata": doc_info["metadata"],
                "fetched_at": datetime.utcnow().isoformat()
            }
            documents.append(doc)
        
        print(f"Fetched {len(documents)} documents from {self.store_name}")
        return documents
    
    def test_connection(self) -> bool:
        """Test document store connection."""
        try:
            return self.connect()
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False


class ConnectorManager:
    """
    Manages multiple data source connectors.
    
    Features:
    - Register/unregister connectors
    - Schedule synchronizations
    - Track sync history
    - Error handling and retries
    """
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "connectors.json"
        self.connectors: Dict[str, BaseConnector] = {}
        self.sync_history: List[SyncResult] = []
        self._load_config()
    
    def _load_config(self):
        """Load connector configurations from disk."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                print(f"Loaded {len(config.get('connectors', []))} connector configs")
    
    def _save_config(self):
        """Save connector configurations to disk."""
        config = {
            "connectors": [
                asdict(conn_config)
                for conn_config in self.connectors.values()
            ],
            "last_updated": datetime.utcnow().isoformat()
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def register_connector(self, config: DataSourceConfig, connector: BaseConnector):
        """Register a new connector."""
        self.connectors[config.id] = connector
        print(f"Registered connector: {config.name} ({config.source_type})")
    
    def unregister_connector(self, connector_id: str):
        """Unregister a connector."""
        if connector_id in self.connectors:
            del self.connectors[connector_id]
            print(f"Unregistered connector: {connector_id}")
    
    def sync_all(self, callback: Optional[Callable[[SyncResult], None]] = None) -> List[SyncResult]:
        """
        Synchronize all registered connectors.
        
        Args:
            callback: Optional callback function for each sync result
            
        Returns:
            List of SyncResult objects
        """
        results = []
        
        for connector_id, connector in self.connectors.items():
            print(f"\nSyncing connector: {connector_id}")
            
            try:
                if not connector.test_connection():
                    raise ConnectionError("Connection test failed")
                
                documents = connector.fetch_documents()
                
                result = SyncResult(
                    source_id=connector_id,
                    synced_at=datetime.utcnow().isoformat(),
                    documents_added=len(documents),
                    documents_updated=0,
                    documents_unchanged=0,
                    errors=[]
                )
                
                results.append(result)
                self.sync_history.append(result)
                
                if callback:
                    callback(result)
                    
            except Exception as e:
                error_result = SyncResult(
                    source_id=connector_id,
                    synced_at=datetime.utcnow().isoformat(),
                    documents_added=0,
                    documents_updated=0,
                    documents_unchanged=0,
                    errors=[str(e)]
                )
                results.append(error_result)
                self.sync_history.append(error_result)
                print(f"Error syncing {connector_id}: {e}")
        
        return results
    
    def get_sync_statistics(self) -> Dict:
        """Get synchronization statistics."""
        total_syncs = len(self.sync_history)
        successful_syncs = sum(1 for s in self.sync_history if not s.errors)
        total_docs = sum(s.documents_added for s in self.sync_history)
        
        return {
            "total_connectors": len(self.connectors),
            "total_syncs": total_syncs,
            "successful_syncs": successful_syncs,
            "failed_syncs": total_syncs - successful_syncs,
            "total_documents_synced": total_docs,
            "last_sync": self.sync_history[-1].synced_at if self.sync_history else None
        }


def create_connector(source_type: str, **kwargs) -> BaseConnector:
    """
    Factory function to create connectors.
    
    Args:
        source_type: Type of connector ("github", "document_store", etc.)
        **kwargs: Connector-specific arguments
        
    Returns:
        BaseConnector instance
    """
    connectors = {
        "github": MockGitHubConnector,
        "document_store": MockDocumentStoreConnector
    }
    
    if source_type not in connectors:
        raise ValueError(f"Unknown connector type: {source_type}")
    
    return connectors[source_type](**kwargs)


if __name__ == "__main__":
    # Example usage
    manager = ConnectorManager()
    
    # Create and register GitHub connector
    gh_config = DataSourceConfig(
        id="gh-main-repo",
        source_type="github",
        name="Main Repository",
        config={"repo": "example/repo"},
        created_at=datetime.utcnow().isoformat()
    )
    gh_connector = create_connector("github", repo_name="example/repo")
    manager.register_connector(gh_config, gh_connector)
    
    # Create and register document store connector
    ds_config = DataSourceConfig(
        id="ds-legal-docs",
        source_type="document_store",
        name="Legal Documents Store",
        config={"store": "legal_docs"},
        created_at=datetime.utcnow().isoformat()
    )
    ds_connector = create_connector("document_store", store_name="legal_docs")
    manager.register_connector(ds_config, ds_connector)
    
    # Run sync
    results = manager.sync_all()
    
    print(f"\nSync Statistics: {manager.get_sync_statistics()}")
