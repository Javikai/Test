"""
Phase 1: Dummy Corpus and Domain Contracts

Creates synthetic legal corpus and contract documents for testing.
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class ContractDocument:
    """Represents a contract document in the corpus."""
    id: str
    title: str
    contract_type: str
    parties: List[str]
    effective_date: str
    expiration_date: Optional[str]
    content: str
    clauses: List[Dict]
    jurisdiction: str
    created_at: str


@dataclass
class LegalPrecedent:
    """Represents a legal precedent or case."""
    id: str
    case_name: str
    court: str
    decision_date: str
    summary: str
    key_holdings: List[str]
    citations: List[str]
    relevance_tags: List[str]


class DummyCorpusGenerator:
    """
    Generates synthetic legal corpus for testing and development.
    
    Creates realistic-looking contracts, precedents, and legal documents
    for RAG system testing without using real confidential data.
    """
    
    CONTRACT_TYPES = [
        "Service Agreement",
        "Employment Contract",
        "Non-Disclosure Agreement",
        "License Agreement",
        "Purchase Order",
        "Lease Agreement",
        "Consulting Agreement",
        "Distribution Agreement"
    ]
    
    JURISDICTIONS = [
        "Delaware",
        "California",
        "New York",
        "Texas",
        "United Kingdom",
        "European Union",
        "Singapore"
    ]
    
    COMPANY_NAMES = [
        "Acme Corp",
        "TechStart Inc",
        "Global Solutions LLC",
        "Innovation Partners",
        "Digital Ventures",
        "CloudFirst Systems",
        "DataDrive Technologies",
        "SecureNet Industries"
    ]
    
    def __init__(self, data_dir: str = "data/corpus"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.corpus_index = self._load_index()
    
    def _load_index(self) -> Dict:
        """Load or initialize corpus index."""
        index_file = self.data_dir / "corpus_index.json"
        if index_file.exists():
            with open(index_file, 'r') as f:
                return json.load(f)
        return {"contracts": [], "precedents": [], "statistics": {}}
    
    def _save_index(self):
        """Persist corpus index to disk."""
        index_file = self.data_dir / "corpus_index.json"
        with open(index_file, 'w') as f:
            json.dump(self.corpus_index, f, indent=2)
    
    def _generate_contract_id(self) -> str:
        """Generate unique contract ID."""
        return f"CTR-{random.randint(10000, 99999)}"
    
    def _generate_precedent_id(self) -> str:
        """Generate unique precedent ID."""
        return f"PREC-{random.randint(1000, 9999)}"
    
    def _generate_random_date(self, start_year: int = 2020, end_year: int = 2025) -> str:
        """Generate random date string."""
        start = datetime(start_year, 1, 1)
        end = datetime(end_year, 12, 31)
        delta = end - start
        random_days = random.randint(0, delta.days)
        return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")
    
    def _generate_clauses(self, contract_type: str) -> List[Dict]:
        """Generate realistic contract clauses based on type."""
        clause_templates = {
            "confidentiality": {
                "title": "Confidentiality",
                "text": "Each party agrees to maintain in confidence all Confidential Information disclosed by the other party."
            },
            "termination": {
                "title": "Termination",
                "text": "Either party may terminate this Agreement upon thirty (30) days written notice to the other party."
            },
            "payment": {
                "title": "Payment Terms",
                "text": "Payment shall be due within thirty (30) days of invoice receipt. Late payments may incur interest charges."
            },
            "liability": {
                "title": "Limitation of Liability",
                "text": "Neither party shall be liable for indirect, incidental, or consequential damages arising from this Agreement."
            },
            "governing_law": {
                "title": "Governing Law",
                "text": "This Agreement shall be governed by the laws of the specified jurisdiction."
            },
            "intellectual_property": {
                "title": "Intellectual Property Rights",
                "text": "All intellectual property developed under this Agreement shall remain the property of the creating party."
            },
            "force_majeure": {
                "title": "Force Majeure",
                "text": "Neither party shall be liable for delays caused by circumstances beyond reasonable control."
            },
            "indemnification": {
                "title": "Indemnification",
                "text": "Each party agrees to indemnify and hold harmless the other party from claims arising from their negligence."
            }
        }
        
        # Select relevant clauses based on contract type
        clause_mapping = {
            "Service Agreement": ["payment", "termination", "liability", "governing_law", "confidentiality"],
            "Employment Contract": ["confidentiality", "intellectual_property", "termination", "governing_law"],
            "Non-Disclosure Agreement": ["confidentiality", "termination", "governing_law", "liability"],
            "License Agreement": ["intellectual_property", "payment", "termination", "liability", "governing_law"],
            "Purchase Order": ["payment", "termination", "liability", "governing_law"],
            "Lease Agreement": ["payment", "termination", "liability", "governing_law"],
            "Consulting Agreement": ["payment", "confidentiality", "intellectual_property", "termination"],
            "Distribution Agreement": ["payment", "confidentiality", "termination", "liability", "governing_law"]
        }
        
        selected_clauses = clause_mapping.get(contract_type, list(clause_templates.keys()))
        clauses = []
        
        for clause_key in selected_clauses:
            if clause_key in clause_templates:
                clause = clause_templates[clause_key].copy()
                clause["id"] = f"CLS-{random.randint(100, 999)}"
                clauses.append(clause)
        
        return clauses
    
    def _generate_contract_content(self, contract: ContractDocument) -> str:
        """Generate full contract text from structured data."""
        parties_str = " and ".join(contract.parties)
        clauses_text = "\n\n".join([
            f"{clause['title']}:\n{clause['text']}"
            for clause in contract.clauses
        ])
        
        content = f"""SERVICE AGREEMENT

This Agreement is entered into as of {contract.effective_date}

BETWEEN:
{parties_str}

WHEREAS, the parties wish to establish terms and conditions for their business relationship;

NOW, THEREFORE, in consideration of the mutual covenants contained herein, the parties agree as follows:

{clauses_text}

IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.

Jurisdiction: {contract.jurisdiction}
Contract ID: {contract.id}
"""
        return content
    
    def generate_contract(self, contract_type: Optional[str] = None) -> ContractDocument:
        """
        Generate a synthetic contract document.
        
        Args:
            contract_type: Optional specific contract type, otherwise random
            
        Returns:
            ContractDocument object
        """
        if not contract_type:
            contract_type = random.choice(self.CONTRACT_TYPES)
        
        # Select random parties (ensure they're different)
        parties = random.sample(self.COMPANY_NAMES, 2)
        
        effective_date = self._generate_random_date()
        expiration_date = self._generate_random_date(
            start_year=int(effective_date[:4]) + 1,
            end_year=int(effective_date[:4]) + 5
        )
        
        clauses = self._generate_clauses(contract_type)
        content = self._generate_contract_content(
            ContractDocument(
                id=self._generate_contract_id(),
                title=f"{contract_type} - {parties[0]} and {parties[1]}",
                contract_type=contract_type,
                parties=parties,
                effective_date=effective_date,
                expiration_date=expiration_date,
                content="",  # Will be filled
                clauses=clauses,
                jurisdiction=random.choice(self.JURISDICTIONS),
                created_at=datetime.utcnow().isoformat()
            )
        )
        
        contract = ContractDocument(
            id=self._generate_contract_id(),
            title=f"{contract_type} - {parties[0]} and {parties[1]}",
            contract_type=contract_type,
            parties=parties,
            effective_date=effective_date,
            expiration_date=expiration_date,
            content=content,
            clauses=clauses,
            jurisdiction=random.choice(self.JURISDICTIONS),
            created_at=datetime.utcnow().isoformat()
        )
        
        # Add to index
        self.corpus_index.setdefault("contracts", []).append(asdict(contract))
        self._save_index()
        
        print(f"Generated contract: {contract.id} - {contract.title}")
        return contract
    
    def generate_contracts_batch(self, count: int = 10) -> List[ContractDocument]:
        """Generate a batch of contracts."""
        contracts = []
        for _ in range(count):
            contract = self.generate_contract()
            contracts.append(contract)
        return contracts
    
    def _generate_precedent_content(self, precedent: LegalPrecedent) -> str:
        """Generate precedent summary text."""
        holdings_text = "\n".join([f"- {h}" for h in precedent.key_holdings])
        citations_text = ", ".join(precedent.citations)
        
        return f"""CASE SUMMARY: {precedent.case_name}

Court: {precedent.court}
Decision Date: {precedent.decision_date}

Summary:
{precedent.summary}

Key Holdings:
{holdings_text}

Citations: {citations_text}

Relevance Tags: {', '.join(precedent.relevance_tags)}
"""
    
    def generate_precedent(self) -> LegalPrecedent:
        """Generate a synthetic legal precedent."""
        case_names = [
            "Smith v. Technology Corp",
            "Johnson v. Global Industries",
            "Williams v. Digital Services LLC",
            "Brown v. Innovation Partners",
            "Davis v. CloudFirst Systems"
        ]
        
        courts = [
            "Supreme Court of Delaware",
            "California Court of Appeals",
            "Southern District of New York",
            "Fifth Circuit Court of Appeals",
            "High Court of Justice (UK)"
        ]
        
        summaries = [
            "Case involving breach of contract in software licensing agreement.",
            "Dispute over intellectual property rights in employment context.",
            "Classification of independent contractor vs employee status.",
            "Enforcement of non-compete agreement provisions.",
            "Liability limitations in cloud service agreements."
        ]
        
        holdings = [
            "Contract terms must be clear and unambiguous to be enforceable.",
            "Employer owns work product created within scope of employment.",
            "Non-compete agreements must be reasonable in scope and duration.",
            "Limitation of liability clauses are enforceable if conspicuous.",
            "Trade secret protection requires reasonable security measures."
        ]
        
        tags = [
            "contract-law", "intellectual-property", "employment-law",
            "liability", "confidentiality", "licensing", "non-compete"
        ]
        
        case_name = random.choice(case_names)
        precedent = LegalPrecedent(
            id=self._generate_precedent_id(),
            case_name=case_name,
            court=random.choice(courts),
            decision_date=self._generate_random_date(2018, 2024),
            summary=random.choice(summaries),
            key_holdings=random.sample(holdings, 2),
            citations=[f"{random.randint(100, 999)} F.{random.randint(1, 3)}d {random.randint(100, 999)}" for _ in range(2)],
            relevance_tags=random.sample(tags, 3)
        )
        
        # Add to index
        self.corpus_index.setdefault("precedents", []).append(asdict(precedent))
        self._save_index()
        
        print(f"Generated precedent: {precedent.id} - {precedent.case_name}")
        return precedent
    
    def generate_precedents_batch(self, count: int = 5) -> List[LegalPrecedent]:
        """Generate a batch of legal precedents."""
        precedents = []
        for _ in range(count):
            precedent = self.generate_precedent()
            precedents.append(precedent)
        return precedents
    
    def get_statistics(self) -> Dict:
        """Get corpus statistics."""
        contracts = self.corpus_index.get("contracts", [])
        precedents = self.corpus_index.get("precedents", [])
        
        contract_types = {}
        for contract in contracts:
            ct = contract["contract_type"]
            contract_types[ct] = contract_types.get(ct, 0) + 1
        
        jurisdictions = {}
        for contract in contracts:
            j = contract["jurisdiction"]
            jurisdictions[j] = jurisdictions.get(j, 0) + 1
        
        return {
            "total_contracts": len(contracts),
            "total_precedents": len(precedents),
            "contract_type_distribution": contract_types,
            "jurisdiction_distribution": jurisdictions,
            "index_file": str(self.data_dir / "corpus_index.json")
        }
    
    def export_corpus(self, output_path: str):
        """Export entire corpus to a JSON file."""
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "statistics": self.get_statistics(),
            "contracts": self.corpus_index.get("contracts", []),
            "precedents": self.corpus_index.get("precedents", [])
        }
        
        with open(output, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        print(f"Corpus exported to: {output}")
        return output


if __name__ == "__main__":
    # Example usage
    generator = DummyCorpusGenerator()
    print("Dummy Corpus Generator Initialized")
    
    # Generate sample data
    contracts = generator.generate_contracts_batch(5)
    precedents = generator.generate_precedents_batch(3)
    
    print(f"\nStatistics: {generator.get_statistics()}")
