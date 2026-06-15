"""
Vyu POC - Main Integration Script

Demonstrates the complete RAG pipeline from data ingestion to answer generation.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.intake import LicenseIntake
from src.corpus import DummyCorpusGenerator
from src.connectors import ConnectorManager, create_connector, DataSourceConfig
from src.retrieval import RetrievalService, ChunkIndexer
from src.generation import RuleBasedAnswerGenerator, AnswerFormatter
from src.evidence import GovernanceManager
from src.memory import ResearchSessionManager
from src.evaluation import EvaluationDataset, RAGEvaluator


def run_demo():
    """Run a complete Vyu POC demonstration."""
    
    print("=" * 60)
    print("VYU POC - AI-Native Research Assistant Demo")
    print("=" * 60)
    
    # ========== Phase 0: License Intake ==========
    print("\n[Phase 0] License Intake System")
    print("-" * 40)
    intake = LicenseIntake()
    stats = intake.get_statistics()
    print(f"License intake initialized: {stats['total_documents']} documents")
    
    # ========== Phase 1: Corpus Generation ==========
    print("\n[Phase 1] Generating Legal Corpus")
    print("-" * 40)
    corpus_gen = DummyCorpusGenerator()
    contracts = corpus_gen.generate_contracts_batch(5)
    precedents = corpus_gen.generate_precedents_batch(3)
    corpus_stats = corpus_gen.get_statistics()
    print(f"Generated {corpus_stats['total_contracts']} contracts and {corpus_stats['total_precedents']} precedents")
    
    # ========== Phase 2: Connectors ==========
    print("\n[Phase 2] Data Source Connectors")
    print("-" * 40)
    connector_mgr = ConnectorManager()
    
    gh_connector = create_connector("github", repo_name="demo/repo")
    gh_config = DataSourceConfig(
        id="gh-demo",
        source_type="github",
        name="Demo Repository",
        config={"repo": "demo/repo"},
        created_at="2024-01-01T00:00:00"
    )
    connector_mgr.register_connector(gh_config, gh_connector)
    
    ds_connector = create_connector("document_store", store_name="legal_docs")
    ds_config = DataSourceConfig(
        id="ds-legal",
        source_type="document_store",
        name="Legal Document Store",
        config={"store": "legal_docs"},
        created_at="2024-01-01T00:00:00"
    )
    connector_mgr.register_connector(ds_config, ds_connector)
    
    sync_results = connector_mgr.sync_all()
    print(f"Synced {len(sync_results)} connectors")
    
    # ========== Phase 3: Retrieval ==========
    print("\n[Phase 3] Document Retrieval")
    print("-" * 40)
    retrieval_service = RetrievalService()
    
    # Ingest corpus into retrieval index
    from dataclasses import asdict
    
    contract_dicts = [
        {"id": c.id, "content": c.content, "metadata": {"type": "contract", "contract_type": c.contract_type}}
        for c in contracts
    ]
    precedent_dicts = [
        {"id": p.id, "content": p.content if hasattr(p, 'content') else f"Case: {p.case_name}", 
         "metadata": {"type": "precedent", "case_name": p.case_name}}
        for p in precedents
    ]
    
    # Convert to dicts for ingest_from_corpus
    contracts_as_dict = [asdict(c) for c in contracts]
    precedents_as_dict = [asdict(p) for p in precedents]
    
    ingest_stats = retrieval_service.ingest_from_corpus(contracts_as_dict, precedents_as_dict)
    print(f"Ingested {ingest_stats['documents_ingested']} documents, created {ingest_stats['total_chunks_created']} chunks")
    
    # Test search
    test_query = "What are the payment terms?"
    search_results = retrieval_service.search(test_query, top_k=3)
    print(f"Search for '{test_query}' returned {len(search_results)} results")
    
    # ========== Phase 4: Answer Generation ==========
    print("\n[Phase 4] Grounded Answer Generation")
    print("-" * 40)
    generator = RuleBasedAnswerGenerator()
    
    context = retrieval_service.get_context_for_generation(test_query)
    sources = [{"id": r.document_id, "content": r.content, "score": r.score, 
                "type": r.metadata.get("type")} for r in search_results]
    
    answer = generator.generate_answer(test_query, context, sources)
    print(f"Generated answer (confidence: {answer.confidence_score:.2%}):")
    print(f"  {answer.answer[:150]}...")
    
    # ========== Phase 5: Evidence & Governance ==========
    print("\n[Phase 5] Evidence Tracking & Governance")
    print("-" * 40)
    gov_manager = GovernanceManager()
    
    governance_record = gov_manager.record_answer_lifecycle(
        user="demo_user",
        query=test_query,
        answer_id=answer.id,
        sources=sources
    )
    print(f"Recorded governance: chain={governance_record['evidence_chain_id']}, evidence_count={governance_record['evidence_count']}")
    
    # ========== Phase 6: Research Memory ==========
    print("\n[Phase 6] Research Session Management")
    print("-" * 40)
    session_mgr = ResearchSessionManager()
    
    session, suggestions = session_mgr.start_research(
        user_id="demo_user",
        query=test_query
    )
    print(f"Started session: {session.id}")
    print(f"Follow-up suggestions: {len(suggestions)}")
    for sug in suggestions[:2]:
        print(f"  - {sug.suggestion}")
    
    # Continue the conversation
    follow_up_suggestions = session_mgr.continue_research(
        session_id=session.id,
        user_query="Are there late payment penalties?",
        assistant_response=answer.answer,
        retrieved_context=context
    )
    print(f"Updated suggestions after follow-up: {len(follow_up_suggestions)}")
    
    # ========== Phase 7: Evaluation ==========
    print("\n[Phase 7] System Evaluation")
    print("-" * 40)
    eval_dataset = EvaluationDataset()
    eval_queries = eval_dataset.generate_sample_queries(3)
    
    evaluator = RAGEvaluator()
    for eq in eval_queries:
        run = evaluator.run_evaluation(eq)
        print(f"Evaluated {eq.id}: P@5={run.metrics['precision_at_5']:.2f}, R@5={run.metrics['recall_at_5']:.2f}")
    
    report = evaluator.generate_report("Demo Evaluation")
    print(f"\nEvaluation Report: {report.name}")
    print(f"  Avg Precision@5: {report.aggregate_metrics['avg_precision_at_5']:.4f}")
    print(f"  Avg Recall@5: {report.aggregate_metrics['avg_recall_at_5']:.4f}")
    print(f"  Avg Groundedness: {report.aggregate_metrics['avg_groundedness']:.4f}")
    
    # ========== Summary ==========
    print("\n" + "=" * 60)
    print("DEMO COMPLETE - System Statistics")
    print("=" * 60)
    
    print(f"\nLicense Intake: {intake.get_statistics()['total_documents']} documents")
    print(f"Corpus: {corpus_stats['total_contracts']} contracts, {corpus_stats['total_precedents']} precedents")
    print(f"Connectors: {connector_mgr.get_sync_statistics()['total_connectors']} registered")
    print(f"Retrieval Index: {retrieval_service.get_statistics()['total_chunks']} chunks")
    print(f"Generation: {generator.get_statistics()['total_answers']} answers generated")
    print(f"Governance: {gov_manager.get_statistics()['evidence_tracking']['total_evidence_items']} evidence items")
    print(f"Sessions: {session_mgr.get_statistics()['session_memory']['total_sessions']} research sessions")
    print(f"Evaluation: {evaluator.get_statistics()['total_runs']} evaluation runs")
    
    print("\n" + "=" * 60)
    print("Vyu POC successfully demonstrated all 8 phases (0-7)!")
    print("=" * 60)
    
    return {
        "intake": intake,
        "corpus": corpus_gen,
        "connectors": connector_mgr,
        "retrieval": retrieval_service,
        "generator": generator,
        "governance": gov_manager,
        "memory": session_mgr,
        "evaluation": evaluator
    }


if __name__ == "__main__":
    run_demo()
