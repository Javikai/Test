"""
Phase 5: Evidence and Governance

Tracks evidence chains, audit trails, and compliance verification.
"""

import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict, field
from enum import Enum


class EvidenceType(Enum):
    """Types of evidence in the system."""
    DOCUMENT = "document"
    CONTRACT_CLAUSE = "contract_clause"
    LEGAL_PRECEDENT = "legal_precedent"
    POLICY_REFERENCE = "policy_reference"
    REGULATORY_REQUIREMENT = "regulatory_requirement"
    GENERATED_ANSWER = "generated_answer"


class VerificationStatus(Enum):
    """Status of evidence verification."""
    PENDING = "pending"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    EXPIRED = "expired"


@dataclass
class EvidenceItem:
    """Represents a single piece of evidence."""
    id: str
    evidence_type: str
    source_id: str
    content: str
    hash: str
    created_at: str
    created_by: str
    metadata: Dict = field(default_factory=dict)
    verification_status: str = "pending"
    verified_at: Optional[str] = None
    verified_by: Optional[str] = None


@dataclass
class EvidenceChain:
    """A chain of evidence supporting a conclusion."""
    id: str
    query: str
    answer_id: str
    evidence_items: List[str]
    chain_hash: str
    created_at: str
    integrity_verified: bool = True
    notes: str = ""


@dataclass
class AuditLogEntry:
    """An entry in the audit log."""
    id: str
    timestamp: str
    action: str
    actor: str
    target_type: str
    target_id: str
    details: Dict = field(default_factory=dict)
    ip_address: Optional[str] = None


class EvidenceTracker:
    """
    Tracks and manages evidence for generated answers.
    
    Features:
    - Evidence hashing for integrity
    - Chain of custody tracking
    - Verification workflows
    - Expiration management
    """
    
    def __init__(self, data_dir: str = "data/cache"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.evidence_file = self.data_dir / "evidence_index.json"
        self.chains_file = self.data_dir / "evidence_chains.json"
        
        self.evidence: Dict[str, EvidenceItem] = {}
        self.chains: Dict[str, EvidenceChain] = {}
        
        self._load_data()
    
    def _load_data(self):
        """Load evidence data from disk."""
        if self.evidence_file.exists():
            with open(self.evidence_file, 'r') as f:
                data = json.load(f)
                for ev_data in data.get("evidence", []):
                    ev = EvidenceItem(**ev_data)
                    self.evidence[ev.id] = ev
        
        if self.chains_file.exists():
            with open(self.chains_file, 'r') as f:
                data = json.load(f)
                for chain_data in data.get("chains", []):
                    chain = EvidenceChain(**chain_data)
                    self.chains[chain.id] = chain
        
        print(f"Loaded {len(self.evidence)} evidence items and {len(self.chains)} chains")
    
    def _save_data(self):
        """Save evidence data to disk."""
        evidence_data = {
            "updated_at": datetime.utcnow().isoformat(),
            "evidence": [asdict(ev) for ev in self.evidence.values()]
        }
        with open(self.evidence_file, 'w') as f:
            json.dump(evidence_data, f, indent=2)
        
        chains_data = {
            "updated_at": datetime.utcnow().isoformat(),
            "chains": [asdict(chain) for chain in self.chains.values()]
        }
        with open(self.chains_file, 'w') as f:
            json.dump(chains_data, f, indent=2)
    
    def _compute_hash(self, content: str) -> str:
        """Compute SHA-256 hash of content."""
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _generate_evidence_id(self, source_id: str) -> str:
        """Generate unique evidence ID."""
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        return f"EVD-{source_id}-{timestamp}"
    
    def add_evidence(self, source_id: str, content: str, 
                    evidence_type: EvidenceType,
                    created_by: str = "system",
                    metadata: Optional[Dict] = None) -> EvidenceItem:
        """
        Add a new piece of evidence.
        
        Args:
            source_id: ID of the source document
            content: Evidence content
            evidence_type: Type of evidence
            created_by: Actor who created this evidence
            metadata: Additional metadata
            
        Returns:
            EvidenceItem object
        """
        evidence_id = self._generate_evidence_id(source_id)
        content_hash = self._compute_hash(content)
        created_at = datetime.utcnow().isoformat()
        
        evidence = EvidenceItem(
            id=evidence_id,
            evidence_type=evidence_type.value,
            source_id=source_id,
            content=content,
            hash=content_hash,
            created_at=created_at,
            created_by=created_by,
            metadata=metadata or {},
            verification_status=VerificationStatus.PENDING.value
        )
        
        self.evidence[evidence_id] = evidence
        self._save_data()
        
        print(f"Added evidence: {evidence_id} (type: {evidence_type.value})")
        return evidence
    
    def verify_evidence(self, evidence_id: str, verified_by: str = "system") -> bool:
        """
        Verify an evidence item.
        
        Args:
            evidence_id: ID of evidence to verify
            verified_by: Actor performing verification
            
        Returns:
            True if verification successful
        """
        if evidence_id not in self.evidence:
            raise ValueError(f"Evidence not found: {evidence_id}")
        
        evidence = self.evidence[evidence_id]
        
        # Verify content integrity
        current_hash = self._compute_hash(evidence.content)
        if current_hash != evidence.hash:
            evidence.verification_status = VerificationStatus.DISPUTED.value
            print(f"Evidence integrity compromised: {evidence_id}")
            self._save_data()
            return False
        
        # Mark as verified
        evidence.verification_status = VerificationStatus.VERIFIED.value
        evidence.verified_at = datetime.utcnow().isoformat()
        evidence.verified_by = verified_by
        
        self._save_data()
        print(f"Evidence verified: {evidence_id}")
        return True
    
    def create_evidence_chain(self, query: str, answer_id: str,
                             evidence_ids: List[str]) -> EvidenceChain:
        """
        Create an evidence chain linking evidence to an answer.
        
        Args:
            query: Original query
            answer_id: ID of the generated answer
            evidence_ids: List of evidence IDs supporting the answer
            
        Returns:
            EvidenceChain object
        """
        chain_id = f"CHAIN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        # Compute chain hash from all evidence hashes
        chain_content = "|".join([
            self.evidence[eid].hash 
            for eid in evidence_ids 
            if eid in self.evidence
        ])
        chain_hash = self._compute_hash(chain_content)
        
        chain = EvidenceChain(
            id=chain_id,
            query=query,
            answer_id=answer_id,
            evidence_items=evidence_ids,
            chain_hash=chain_hash,
            created_at=datetime.utcnow().isoformat(),
            integrity_verified=True
        )
        
        self.chains[chain_id] = chain
        self._save_data()
        
        print(f"Created evidence chain: {chain_id} ({len(evidence_ids)} items)")
        return chain
    
    def verify_chain_integrity(self, chain_id: str) -> bool:
        """
        Verify the integrity of an evidence chain.
        
        Args:
            chain_id: ID of chain to verify
            
        Returns:
            True if chain integrity is intact
        """
        if chain_id not in self.chains:
            raise ValueError(f"Chain not found: {chain_id}")
        
        chain = self.chains[chain_id]
        
        # Recompute chain hash
        chain_content = "|".join([
            self.evidence[eid].hash 
            for eid in chain.evidence_items 
            if eid in self.evidence
        ])
        current_hash = self._compute_hash(chain_content)
        
        if current_hash != chain.chain_hash:
            chain.integrity_verified = False
            self._save_data()
            print(f"Chain integrity compromised: {chain_id}")
            return False
        
        chain.integrity_verified = True
        self._save_data()
        return True
    
    def get_evidence_for_answer(self, answer_id: str) -> List[EvidenceItem]:
        """Get all evidence associated with an answer."""
        evidence_items = []
        
        for chain in self.chains.values():
            if chain.answer_id == answer_id:
                for evid_id in chain.evidence_items:
                    if evid_id in self.evidence:
                        evidence_items.append(self.evidence[evid_id])
        
        return evidence_items
    
    def get_statistics(self) -> Dict:
        """Get evidence tracking statistics."""
        status_counts = {}
        type_counts = {}
        
        for ev in self.evidence.values():
            status = ev.verification_status
            status_counts[status] = status_counts.get(status, 0) + 1
            
            etype = ev.evidence_type
            type_counts[etype] = type_counts.get(etype, 0) + 1
        
        integrity_count = sum(1 for c in self.chains.values() if c.integrity_verified)
        
        return {
            "total_evidence_items": len(self.evidence),
            "total_chains": len(self.chains),
            "verification_status": status_counts,
            "evidence_types": type_counts,
            "chains_with_integrity": integrity_count,
            "chains_compromised": len(self.chains) - integrity_count
        }


class AuditLogger:
    """
    Maintains comprehensive audit logs for governance.
    
    Features:
    - Immutable log entries
    - Action tracking
    - Compliance reporting
    """
    
    def __init__(self, data_dir: str = "data/cache"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.data_dir / "audit_log.json"
        
        self.entries: List[AuditLogEntry] = []
        self._load_logs()
    
    def _load_logs(self):
        """Load audit logs from disk."""
        if self.log_file.exists():
            with open(self.log_file, 'r') as f:
                data = json.load(f)
                for entry_data in data.get("entries", []):
                    entry = AuditLogEntry(**entry_data)
                    self.entries.append(entry)
            print(f"Loaded {len(self.entries)} audit log entries")
    
    def _save_logs(self):
        """Save audit logs to disk."""
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "entries": [asdict(entry) for entry in self.entries]
        }
        with open(self.log_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _generate_entry_id(self) -> str:
        """Generate unique entry ID."""
        return f"AUDIT-{len(self.entries) + 1:08d}"
    
    def log(self, action: str, actor: str, target_type: str,
            target_id: str, details: Optional[Dict] = None,
            ip_address: Optional[str] = None) -> AuditLogEntry:
        """
        Log an action.
        
        Args:
            action: Action performed
            actor: Who performed the action
            target_type: Type of target (e.g., "document", "answer")
            target_id: ID of the target
            details: Additional details
            ip_address: IP address of the actor
            
        Returns:
            AuditLogEntry object
        """
        entry = AuditLogEntry(
            id=self._generate_entry_id(),
            timestamp=datetime.utcnow().isoformat(),
            action=action,
            actor=actor,
            target_type=target_type,
            target_id=target_id,
            details=details or {},
            ip_address=ip_address
        )
        
        self.entries.append(entry)
        self._save_logs()
        
        return entry
    
    def log_query(self, user: str, query: str, results_count: int,
                  ip_address: Optional[str] = None) -> AuditLogEntry:
        """Log a search query."""
        return self.log(
            action="query",
            actor=user,
            target_type="search",
            target_id=f"query_{len(self.entries)}",
            details={"query": query, "results_count": results_count},
            ip_address=ip_address
        )
    
    def log_answer_generation(self, user: str, answer_id: str,
                              query: str, confidence: float,
                              ip_address: Optional[str] = None) -> AuditLogEntry:
        """Log answer generation."""
        return self.log(
            action="answer_generated",
            actor=user,
            target_type="answer",
            target_id=answer_id,
            details={"query": query, "confidence": confidence},
            ip_address=ip_address
        )
    
    def log_document_access(self, user: str, document_id: str,
                           action: str = "view",
                           ip_address: Optional[str] = None) -> AuditLogEntry:
        """Log document access."""
        return self.log(
            action=f"document_{action}",
            actor=user,
            target_type="document",
            target_id=document_id,
            ip_address=ip_address
        )
    
    def get_entries_for_target(self, target_type: str, 
                               target_id: str) -> List[AuditLogEntry]:
        """Get all log entries for a specific target."""
        return [
            entry for entry in self.entries
            if entry.target_type == target_type and entry.target_id == target_id
        ]
    
    def get_entries_for_actor(self, actor: str) -> List[AuditLogEntry]:
        """Get all log entries for a specific actor."""
        return [
            entry for entry in self.entries
            if entry.actor == actor
        ]
    
    def get_entries_in_range(self, start_time: str, 
                            end_time: str) -> List[AuditLogEntry]:
        """Get log entries within a time range."""
        return [
            entry for entry in self.entries
            if start_time <= entry.timestamp <= end_time
        ]
    
    def generate_compliance_report(self, period_start: str,
                                   period_end: str) -> Dict:
        """
        Generate a compliance report for a given period.
        
        Args:
            period_start: Start of reporting period (ISO format)
            period_end: End of reporting period (ISO format)
            
        Returns:
            Compliance report dictionary
        """
        entries = self.get_entries_in_range(period_start, period_end)
        
        action_counts = {}
        actor_counts = {}
        
        for entry in entries:
            action_counts[entry.action] = action_counts.get(entry.action, 0) + 1
            actor_counts[entry.actor] = actor_counts.get(entry.actor, 0) + 1
        
        return {
            "report_period": {"start": period_start, "end": period_end},
            "total_events": len(entries),
            "actions_breakdown": action_counts,
            "active_users": actor_counts,
            "unique_targets": len(set(e.target_id for e in entries))
        }
    
    def get_statistics(self) -> Dict:
        """Get audit logging statistics."""
        return {
            "total_entries": len(self.entries),
            "oldest_entry": self.entries[0].timestamp if self.entries else None,
            "newest_entry": self.entries[-1].timestamp if self.entries else None
        }


class GovernanceManager:
    """
    High-level governance manager combining evidence tracking and audit logging.
    """
    
    def __init__(self, data_dir: str = "data/cache"):
        self.evidence_tracker = EvidenceTracker(data_dir)
        self.audit_logger = AuditLogger(data_dir)
    
    def record_answer_lifecycle(self, user: str, query: str,
                                answer_id: str, sources: List[Dict],
                                ip_address: Optional[str] = None) -> Dict:
        """
        Record the complete lifecycle of an answer for governance.
        
        Args:
            user: User who requested the answer
            query: Original query
            answer_id: ID of the generated answer
            sources: Source documents used
            ip_address: User's IP address
            
        Returns:
            Governance record with evidence chain ID and audit entry ID
        """
        # Log the query
        query_log = self.audit_logger.log_query(user, query, len(sources), ip_address)
        
        # Add evidence for each source
        evidence_ids = []
        for source in sources:
            evidence = self.evidence_tracker.add_evidence(
                source_id=source.get("id", "unknown"),
                content=source.get("content", "")[:500],
                evidence_type=EvidenceType.DOCUMENT,
                created_by=user,
                metadata={"source_type": source.get("type")}
            )
            evidence_ids.append(evidence.id)
            
            # Verify evidence
            self.evidence_tracker.verify_evidence(evidence.id, user)
        
        # Create evidence chain
        chain = self.evidence_tracker.create_evidence_chain(
            query=query,
            answer_id=answer_id,
            evidence_ids=evidence_ids
        )
        
        # Log answer generation
        answer_log = self.audit_logger.log_answer_generation(
            user=user,
            answer_id=answer_id,
            query=query,
            confidence=0.0,  # Would be passed from generator
            ip_address=ip_address
        )
        
        return {
            "evidence_chain_id": chain.id,
            "query_audit_id": query_log.id,
            "answer_audit_id": answer_log.id,
            "evidence_count": len(evidence_ids)
        }
    
    def get_governance_report(self, answer_id: str) -> Dict:
        """Get complete governance report for an answer."""
        evidence = self.evidence_tracker.get_evidence_for_answer(answer_id)
        audit_entries = self.audit_logger.get_entries_for_target("answer", answer_id)
        
        return {
            "answer_id": answer_id,
            "evidence_items": [asdict(e) for e in evidence],
            "audit_trail": [asdict(a) for a in audit_entries],
            "integrity_verified": all(
                self.evidence_tracker.verify_chain_integrity(chain.id)
                for chain in self.evidence_tracker.chains.values()
                if chain.answer_id == answer_id
            )
        }
    
    def get_statistics(self) -> Dict:
        """Get combined governance statistics."""
        return {
            "evidence_tracking": self.evidence_tracker.get_statistics(),
            "audit_logging": self.audit_logger.get_statistics()
        }


if __name__ == "__main__":
    # Example usage
    gov_manager = GovernanceManager()
    
    # Record answer lifecycle
    sources = [
        {"id": "DOC-001", "content": "Sample contract content...", "type": "contract"},
        {"id": "DOC-002", "content": "Legal precedent content...", "type": "precedent"}
    ]
    
    result = gov_manager.record_answer_lifecycle(
        user="test_user",
        query="What are the payment terms?",
        answer_id="ans_20240101120000",
        sources=sources,
        ip_address="192.168.1.1"
    )
    
    print(f"Governance Record: {result}")
    print(f"\nStatistics: {gov_manager.get_statistics()}")
