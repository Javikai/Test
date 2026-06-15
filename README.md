# Vyu POC - AI-Native Research Assistant for Legal and Compliance Teams

A comprehensive Retrieval-Augmented Generation (RAG) system designed for legal research, contract analysis, and compliance verification with evidence tracking.

## Overview

This POC implements all 8 phases (0-7) of the Vyu architecture as specified in the implementation roadmap:

| Phase | Component | Description |
|-------|-----------|-------------|
| 0 | License Intake | Repository and license file ingestion with deduplication |
| 1 | Corpus Generation | Synthetic legal corpus (contracts, precedents) for testing |
| 2 | Connectors | Data source connectors (GitHub, document stores) |
| 3 | Retrieval | Document indexing and BM25-based retrieval |
| 4 | Generation | Rule-based grounded answer generation with citations |
| 5 | Evidence & Governance | Evidence chains, audit trails, compliance tracking |
| 6 | Research Memory | Multi-turn conversation sessions with follow-up suggestions |
| 7 | Evaluation | RAG-Gym-style performance evaluation framework |

## Project Structure

```
/workspace
├── src/                      # Source code modules
│   ├── intake/               # Phase 0: License intake
│   ├── corpus/               # Phase 1: Corpus generation
│   ├── connectors/           # Phase 2: Data connectors
│   ├── retrieval/            # Phase 3: Document retrieval
│   ├── generation/           # Phase 4: Answer generation
│   ├── evidence/             # Phase 5: Evidence & governance
│   ├── memory/               # Phase 6: Research sessions
│   └── evaluation/           # Phase 7: System evaluation
├── data/                     # Data storage
│   ├── licenses/             # Ingested license files
│   ├── contracts/            # Contract documents
│   ├── corpus/               # Generated corpus
│   └── cache/                # Indexes and caches
├── config/                   # Configuration files
├── tests/                    # Test suite
├── main.py                   # Demo script
└── README.md                 # This file
```

## Quick Start

Run the complete demo:

```bash
python main.py
```

This demonstrates all 8 phases of the system in sequence.

## Usage Examples

### Phase 0: License Intake

```python
from src.intake import LicenseIntake

intake = LicenseIntake()
doc = intake.ingest_file("path/to/LICENSE")
stats = intake.get_statistics()
```

### Phase 1: Corpus Generation

```python
from src.corpus import DummyCorpusGenerator

generator = DummyCorpusGenerator()
contracts = generator.generate_contracts_batch(10)
precedents = generator.generate_precedents_batch(5)
```

### Phase 2: Connectors

```python
from src.connectors import ConnectorManager, create_connector

manager = ConnectorManager()
connector = create_connector("github", repo_name="org/repo")
results = manager.sync_all()
```

### Phase 3: Retrieval

```python
from src.retrieval import RetrievalService

service = RetrievalService()
service.indexer.index_document("doc1", "Document content here...")
results = service.search("search query", top_k=5)
```

### Phase 4: Answer Generation

```python
from src.generation import RuleBasedAnswerGenerator

generator = RuleBasedAnswerGenerator()
answer = generator.generate_answer(
    query="What are the payment terms?",
    context="Retrieved context...",
    sources=[{"id": "doc1", "content": "...", "score": 0.9}]
)
```

### Phase 5: Evidence & Governance

```python
from src.evidence import GovernanceManager

gov = GovernanceManager()
record = gov.record_answer_lifecycle(
    user="user1",
    query="Legal question?",
    answer_id="ans_123",
    sources=[...]
)
```

### Phase 6: Research Memory

```python
from src.memory import ResearchSessionManager

session_mgr = ResearchSessionManager()
session, suggestions = session_mgr.start_research(
    user_id="user1",
    query="Initial research question"
)
```

### Phase 7: Evaluation

```python
from src.evaluation import EvaluationDataset, RAGEvaluator

dataset = EvaluationDataset()
queries = dataset.generate_sample_queries(10)

evaluator = RAGEvaluator()
report = evaluator.generate_report("Evaluation v1")
```

## Key Features

- **No External Dependencies**: Pure Python implementation using only standard library
- **Evidence Tracking**: Complete chain of custody for all generated answers
- **Audit Logging**: Comprehensive compliance-ready audit trails
- **Multi-turn Sessions**: Conversation memory with intelligent follow-up suggestions
- **Evaluation Framework**: Built-in metrics (Precision@K, Recall@K, NDCG, Groundedness)

## Architecture Notes

This POC uses rule-based implementations for core components:
- **Retrieval**: BM25 algorithm instead of vector embeddings
- **Generation**: Template-based answers instead of LLMs
- **Connectors**: Mock implementations instead of live API connections

For production use, replace these with:
- Vector databases (FAISS, Pinecone, Weaviate)
- LLM APIs (OpenAI, Anthropic, or self-hosted models)
- Real API connectors (GitHub API, SharePoint API, etc.)

## License

MIT License - See LICENSE file for details.