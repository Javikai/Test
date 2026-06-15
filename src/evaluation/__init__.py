"""
Phase 7: RAG-Gym-Style Evaluation

Evaluation framework for measuring RAG system performance.
"""

import json
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum


class EvaluationMetric(Enum):
    """Types of evaluation metrics."""
    RETRIEVAL_PRECISION = "retrieval_precision"
    RETRIEVAL_RECALL = "retrieval_recall"
    ANSWER_RELEVANCE = "answer_relevance"
    ANSWER_ACCURACY = "answer_accuracy"
    GROUNDEDNESS = "groundedness"
    RESPONSE_LATENCY = "response_latency"


@dataclass
class EvaluationQuery:
    """A query for evaluation with ground truth."""
    id: str
    query: str
    expected_answer: str
    relevant_documents: List[str]
    category: str
    difficulty: str = "medium"  # easy, medium, hard
    created_at: str = ""


@dataclass
class EvaluationRun:
    """Results from a single evaluation run."""
    id: str
    query_id: str
    retrieved_docs: List[str]
    generated_answer: str
    metrics: Dict
    run_at: str


@dataclass
class EvaluationReport:
    """Comprehensive evaluation report."""
    id: str
    name: str
    total_queries: int
    completed_runs: int
    aggregate_metrics: Dict
    run_details: List[Dict]
    created_at: str
    recommendations: List[str] = None


class MetricsCalculator:
    """
    Calculates various evaluation metrics for RAG systems.
    """
    
    @staticmethod
    def precision_at_k(retrieved: List[str], relevant: List[str], k: int = 5) -> float:
        """
        Calculate Precision@K.
        
        Args:
            retrieved: List of retrieved document IDs
            relevant: List of relevant document IDs (ground truth)
            k: Number of top results to consider
            
        Returns:
            Precision score between 0 and 1
        """
        top_k = retrieved[:k]
        if not top_k:
            return 0.0
        
        hits = sum(1 for doc_id in top_k if doc_id in relevant)
        return hits / len(top_k)
    
    @staticmethod
    def recall_at_k(retrieved: List[str], relevant: List[str], k: int = 5) -> float:
        """
        Calculate Recall@K.
        
        Args:
            retrieved: List of retrieved document IDs
            relevant: List of relevant document IDs (ground truth)
            k: Number of top results to consider
            
        Returns:
            Recall score between 0 and 1
        """
        if not relevant:
            return 0.0
        
        top_k = retrieved[:k]
        hits = sum(1 for doc_id in top_k if doc_id in relevant)
        return hits / len(relevant)
    
    @staticmethod
    def ndcg_at_k(retrieved: List[str], relevant: List[str], k: int = 5) -> float:
        """
        Calculate Normalized Discounted Cumulative Gain (NDCG)@K.
        
        Args:
            retrieved: List of retrieved document IDs (ordered by relevance)
            relevant: List of relevant document IDs (ground truth)
            k: Number of top results to consider
            
        Returns:
            NDCG score between 0 and 1
        """
        if not retrieved or not relevant:
            return 0.0
        
        # Calculate DCG
        dcg = 0.0
        for i, doc_id in enumerate(retrieved[:k]):
            if doc_id in relevant:
                # Binary relevance (1 if relevant, 0 otherwise)
                rel = 1
                dcg += rel / (i + 1)
        
        # Calculate ideal DCG
        ideal_dcg = 0.0
        num_relevant = min(len(relevant), k)
        for i in range(num_relevant):
            ideal_dcg += 1 / (i + 1)
        
        return dcg / ideal_dcg if ideal_dcg > 0 else 0.0
    
    @staticmethod
    def calculate_answer_similarity(generated: str, expected: str) -> float:
        """
        Calculate similarity between generated and expected answers.
        
        Uses simple word overlap for POC purposes.
        In production, use semantic similarity (e.g., embeddings).
        
        Args:
            generated: Generated answer text
            expected: Expected/ground truth answer text
            
        Returns:
            Similarity score between 0 and 1
        """
        gen_words = set(generated.lower().split())
        exp_words = set(expected.lower().split())
        
        if not gen_words or not exp_words:
            return 0.0
        
        intersection = gen_words & exp_words
        union = gen_words | exp_words
        
        return len(intersection) / len(union)
    
    @staticmethod
    def calculate_groundedness(answer: str, sources: List[str]) -> float:
        """
        Calculate how well an answer is grounded in sources.
        
        Measures what portion of the answer can be traced to source documents.
        
        Args:
            answer: Generated answer text
            sources: List of source document contents used
            
        Returns:
            Groundedness score between 0 and 1
        """
        if not sources:
            return 0.0
        
        answer_words = set(answer.lower().split())
        all_source_words = set()
        
        for source in sources:
            all_source_words.update(source.lower().split())
        
        if not all_source_words:
            return 0.0
        
        # Calculate what portion of answer words appear in sources
        grounded_words = answer_words & all_source_words
        
        return len(grounded_words) / len(answer_words) if answer_words else 0.0
    
    @staticmethod
    def calculate_latency(start_time: float, end_time: float) -> float:
        """Calculate response latency in seconds."""
        return end_time - start_time


class EvaluationDataset:
    """
    Manages evaluation datasets with queries and ground truth.
    """
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.dataset_file = self.data_dir / "evaluation_dataset.json"
        
        self.queries: Dict[str, EvaluationQuery] = {}
        self._load_dataset()
    
    def _load_dataset(self):
        """Load evaluation dataset from disk."""
        if self.dataset_file.exists():
            with open(self.dataset_file, 'r') as f:
                data = json.load(f)
                for q_data in data.get("queries", []):
                    query = EvaluationQuery(**q_data)
                    self.queries[query.id] = query
            print(f"Loaded {len(self.queries)} evaluation queries")
    
    def _save_dataset(self):
        """Save evaluation dataset to disk."""
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "queries": [asdict(q) for q in self.queries.values()]
        }
        with open(self.dataset_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def add_query(self, query: str, expected_answer: str,
                  relevant_documents: List[str],
                  category: str = "general",
                  difficulty: str = "medium") -> EvaluationQuery:
        """
        Add a new evaluation query.
        
        Args:
            query: The evaluation query
            expected_answer: Expected/gold standard answer
            relevant_documents: List of document IDs that should be retrieved
            category: Query category
            difficulty: Difficulty level
            
        Returns:
            EvaluationQuery object
        """
        query_id = f"EVAL-Q{len(self.queries) + 1:04d}"
        
        eval_query = EvaluationQuery(
            id=query_id,
            query=query,
            expected_answer=expected_answer,
            relevant_documents=relevant_documents,
            category=category,
            difficulty=difficulty,
            created_at=datetime.utcnow().isoformat()
        )
        
        self.queries[query_id] = eval_query
        self._save_dataset()
        
        return eval_query
    
    def generate_sample_queries(self, count: int = 10) -> List[EvaluationQuery]:
        """Generate sample evaluation queries for testing."""
        sample_queries = [
            {
                "query": "What are typical payment terms in service agreements?",
                "expected_answer": "Payment terms typically specify net 30 days from invoice receipt.",
                "relevant_documents": ["contract_001", "contract_005"],
                "category": "contract",
                "difficulty": "easy"
            },
            {
                "query": "What liability limitations are common in contracts?",
                "expected_answer": "Contracts often limit liability for indirect and consequential damages.",
                "relevant_documents": ["contract_002", "contract_003", "precedent_001"],
                "category": "liability",
                "difficulty": "medium"
            },
            {
                "query": "How do courts interpret ambiguous contract terms?",
                "expected_answer": "Courts typically construe ambiguous terms against the drafter (contra proferentem).",
                "relevant_documents": ["precedent_001", "precedent_003"],
                "category": "legal_precedent",
                "difficulty": "hard"
            },
            {
                "query": "What compliance requirements apply to data handling?",
                "expected_answer": "Data handling must comply with applicable privacy regulations and security standards.",
                "relevant_documents": ["policy_001", "policy_003"],
                "category": "compliance",
                "difficulty": "medium"
            },
            {
                "query": "When can a contract be terminated early?",
                "expected_answer": "Contracts may be terminated early for cause, breach, or with proper notice as specified.",
                "relevant_documents": ["contract_001", "contract_004"],
                "category": "contract",
                "difficulty": "easy"
            }
        ]
        
        queries = []
        for i, sq in enumerate(sample_queries[:count]):
            query = self.add_query(
                query=sq["query"],
                expected_answer=sq["expected_answer"],
                relevant_documents=sq["relevant_documents"],
                category=sq["category"],
                difficulty=sq["difficulty"]
            )
            queries.append(query)
        
        return queries
    
    def get_queries_by_category(self, category: str) -> List[EvaluationQuery]:
        """Get all queries in a category."""
        return [q for q in self.queries.values() if q.category == category]
    
    def get_queries_by_difficulty(self, difficulty: str) -> List[EvaluationQuery]:
        """Get all queries at a difficulty level."""
        return [q for q in self.queries.values() if q.difficulty == difficulty]
    
    def get_statistics(self) -> Dict:
        """Get dataset statistics."""
        categories = {}
        difficulties = {}
        
        for query in self.queries.values():
            categories[query.category] = categories.get(query.category, 0) + 1
            difficulties[query.difficulty] = difficulties.get(query.difficulty, 0) + 1
        
        return {
            "total_queries": len(self.queries),
            "categories": categories,
            "difficulties": difficulties
        }


class RAGEvaluator:
    """
    Main evaluator class for RAG system performance assessment.
    """
    
    def __init__(self, retrieval_service=None, generator=None):
        self.retrieval_service = retrieval_service
        self.generator = generator
        self.metrics_calc = MetricsCalculator()
        self.evaluation_runs: List[EvaluationRun] = []
        self.reports: Dict[str, EvaluationReport] = {}
    
    def run_evaluation(self, query: EvaluationQuery, 
                       mock_retrieved: Optional[List[str]] = None,
                       mock_answer: Optional[str] = None) -> EvaluationRun:
        """
        Run evaluation on a single query.
        
        Args:
            query: EvaluationQuery to evaluate
            mock_retrieved: Mock retrieved documents (for testing without full system)
            mock_answer: Mock generated answer (for testing without full system)
            
        Returns:
            EvaluationRun object with metrics
        """
        run_id = f"RUN-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
        
        # Get retrieved documents (use mock or actual retrieval)
        if mock_retrieved:
            retrieved_docs = mock_retrieved
        elif self.retrieval_service:
            results = self.retrieval_service.search(query.query, top_k=5)
            retrieved_docs = [r.document_id for r in results]
        else:
            # Simulate retrieval for demo
            retrieved_docs = query.relevant_documents[:3]
            if random.random() > 0.5:
                retrieved_docs.append("irrelevant_doc")
        
        # Get generated answer (use mock or actual generation)
        if mock_answer:
            generated_answer = mock_answer
        elif self.generator:
            context = self._get_context_for_query(query.query)
            sources = self._get_sources(retrieved_docs)
            answer = self.generator.generate_answer(query.query, context, sources)
            generated_answer = answer.answer
        else:
            # Simulate answer for demo
            generated_answer = f"Based on retrieved documents, {query.expected_answer.lower()}"
        
        # Calculate metrics
        metrics = {
            "precision_at_5": self.metrics_calc.precision_at_k(
                retrieved_docs, query.relevant_documents, k=5
            ),
            "recall_at_5": self.metrics_calc.recall_at_k(
                retrieved_docs, query.relevant_documents, k=5
            ),
            "ndcg_at_5": self.metrics_calc.ndcg_at_k(
                retrieved_docs, query.relevant_documents, k=5
            ),
            "answer_similarity": self.metrics_calc.calculate_answer_similarity(
                generated_answer, query.expected_answer
            ),
            "groundedness": self.metrics_calc.calculate_groundedness(
                generated_answer, [query.expected_answer]  # Simplified
            )
        }
        
        run = EvaluationRun(
            id=run_id,
            query_id=query.id,
            retrieved_docs=retrieved_docs,
            generated_answer=generated_answer,
            metrics=metrics,
            run_at=datetime.utcnow().isoformat()
        )
        
        self.evaluation_runs.append(run)
        return run
    
    def _get_context_for_query(self, query: str) -> str:
        """Get context for a query (placeholder)."""
        return f"Context for: {query}"
    
    def _get_sources(self, doc_ids: List[str]) -> List[Dict]:
        """Get source documents (placeholder)."""
        return [{"id": did, "content": f"Content of {did}", "score": 0.8} for did in doc_ids]
    
    def generate_report(self, name: str, 
                       run_ids: Optional[List[str]] = None) -> EvaluationReport:
        """
        Generate comprehensive evaluation report.
        
        Args:
            name: Report name
            run_ids: Specific runs to include (all recent if None)
            
        Returns:
            EvaluationReport object
        """
        # Select runs to include
        if run_ids:
            runs = [r for r in self.evaluation_runs if r.id in run_ids]
        else:
            runs = self.evaluation_runs[-20:]  # Last 20 runs
        
        if not runs:
            raise ValueError("No evaluation runs found")
        
        # Aggregate metrics
        aggregate = {
            "avg_precision_at_5": sum(r.metrics["precision_at_5"] for r in runs) / len(runs),
            "avg_recall_at_5": sum(r.metrics["recall_at_5"] for r in runs) / len(runs),
            "avg_ndcg_at_5": sum(r.metrics["ndcg_at_5"] for r in runs) / len(runs),
            "avg_answer_similarity": sum(r.metrics["answer_similarity"] for r in runs) / len(runs),
            "avg_groundedness": sum(r.metrics["groundedness"] for r in runs) / len(runs)
        }
        
        # Generate recommendations
        recommendations = self._generate_recommendations(aggregate)
        
        report = EvaluationReport(
            id=f"REPORT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            name=name,
            total_queries=len(self.evaluation_runs),
            completed_runs=len(runs),
            aggregate_metrics=aggregate,
            run_details=[asdict(r) for r in runs],
            created_at=datetime.utcnow().isoformat(),
            recommendations=recommendations
        )
        
        self.reports[report.id] = report
        return report
    
    def _generate_recommendations(self, metrics: Dict) -> List[str]:
        """Generate improvement recommendations based on metrics."""
        recommendations = []
        
        if metrics.get("avg_precision_at_5", 0) < 0.6:
            recommendations.append(
                "Consider improving retrieval precision by refining chunking strategy or adding metadata filters."
            )
        
        if metrics.get("avg_recall_at_5", 0) < 0.6:
            recommendations.append(
                "Low recall suggests relevant documents are being missed. Consider expanding search scope."
            )
        
        if metrics.get("avg_answer_similarity", 0) < 0.4:
            recommendations.append(
                "Answer similarity is low. Consider fine-tuning the generation model or providing better context."
            )
        
        if metrics.get("avg_groundedness", 0) < 0.5:
            recommendations.append(
                "Answers may contain hallucinations. Implement stricter grounding constraints."
            )
        
        if not recommendations:
            recommendations.append("System performance is within acceptable ranges. Continue monitoring.")
        
        return recommendations
    
    def get_statistics(self) -> Dict:
        """Get evaluation statistics."""
        return {
            "total_runs": len(self.evaluation_runs),
            "total_reports": len(self.reports),
            "recent_runs": len(self.evaluation_runs[-10:])
        }


if __name__ == "__main__":
    # Example usage
    dataset = EvaluationDataset()
    
    # Generate sample queries
    queries = dataset.generate_sample_queries(5)
    print(f"Created {len(queries)} evaluation queries")
    
    # Create evaluator
    evaluator = RAGEvaluator()
    
    # Run evaluations
    print("\nRunning evaluations...")
    for query in queries:
        run = evaluator.run_evaluation(query)
        print(f"  Query {query.id}: Precision={run.metrics['precision_at_5']:.2f}, "
              f"Recall={run.metrics['recall_at_5']:.2f}")
    
    # Generate report
    report = evaluator.generate_report("POC Evaluation v1")
    
    print(f"\n=== Evaluation Report: {report.name} ===")
    print(f"Completed Runs: {report.completed_runs}")
    print(f"\nAggregate Metrics:")
    for metric, value in report.aggregate_metrics.items():
        print(f"  {metric}: {value:.4f}")
    
    print(f"\nRecommendations:")
    for rec in report.recommendations:
        print(f"  - {rec}")
    
    print(f"\nStatistics: {evaluator.get_statistics()}")
