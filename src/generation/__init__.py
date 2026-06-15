"""
Phase 4: Grounded Answer Generation

Generates answers grounded in retrieved evidence with citation support.
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class GeneratedAnswer:
    """Represents a generated answer with grounding."""
    id: str
    query: str
    answer: str
    confidence_score: float
    citations: List[Dict]
    generated_at: str
    model_used: str = "rule_based"


@dataclass
class AnswerSection:
    """A section of an answer with associated evidence."""
    section_id: str
    content: str
    source_references: List[str]
    reasoning: str


class RuleBasedAnswerGenerator:
    """
    Rule-based answer generator for POC purposes.
    
    In production, this would be replaced with LLM-based generation.
    This implementation demonstrates the structure and grounding mechanism.
    """
    
    def __init__(self):
        self.answer_templates = self._load_templates()
        self.generation_history: List[GeneratedAnswer] = []
    
    def _load_templates(self) -> Dict:
        """Load answer templates for different query types."""
        return {
            "contract_query": {
                "pattern": ["contract", "agreement", "terms", "clause"],
                "template": "Based on the contract documents retrieved, {content}"
            },
            "precedent_query": {
                "pattern": ["case", "court", "precedent", "ruling", "held"],
                "template": "According to legal precedents, {content}"
            },
            "compliance_query": {
                "pattern": ["compliance", "regulation", "requirement", "must"],
                "template": "For compliance matters, {content}"
            },
            "general_query": {
                "pattern": [],
                "template": "Based on the available documents, {content}"
            }
        }
    
    def _detect_query_type(self, query: str) -> str:
        """Detect the type of query based on keywords."""
        query_lower = query.lower()
        
        for query_type, config in self.answer_templates.items():
            if query_type == "general_query":
                continue
            
            if any(pattern in query_lower for pattern in config["pattern"]):
                return query_type
        
        return "general_query"
    
    def _extract_key_info(self, context: str) -> Dict:
        """Extract key information from retrieved context."""
        info = {
            "parties": [],
            "dates": [],
            "amounts": [],
            "obligations": [],
            "key_terms": []
        }
        
        # Simple extraction patterns
        import re
        
        # Extract party names (capitalized words followed by Corp/Inc/LLC)
        parties = re.findall(r'[A-Z][a-z]+ (?:Corp|Inc|LLC|Ltd|Company)', context)
        info["parties"] = list(set(parties))
        
        # Extract dates
        dates = re.findall(r'\d{4}-\d{2}-\d{2}', context)
        info["dates"] = dates
        
        # Extract monetary amounts
        amounts = re.findall(r'\$[\d,]+(?:\.\d{2})?', context)
        info["amounts"] = amounts
        
        # Extract obligation indicators
        obligation_patterns = [
            r'shall (?:pay|deliver|provide|maintain)',
            r'must (?:comply|ensure|submit)',
            r'agrees to (?:perform|deliver)'
        ]
        for pattern in obligation_patterns:
            matches = re.findall(pattern, context, re.IGNORECASE)
            info["obligations"].extend(matches)
        
        return info
    
    def _generate_citation(self, source: Dict, relevance_score: float) -> Dict:
        """Generate a citation from a retrieval result."""
        source_type = source.get("type", "unknown")
        
        citation = {
            "source_id": source.get("id", source.get("chunk_id", "unknown")),
            "source_type": source_type,
            "relevance_score": relevance_score,
            "excerpt": source.get("content", "")[:200],
            "metadata": {}
        }
        
        if source_type == "contract":
            citation["metadata"] = {
                "contract_type": source.get("contract_type"),
                "parties": source.get("parties"),
                "jurisdiction": source.get("jurisdiction")
            }
        elif source_type == "precedent":
            citation["metadata"] = {
                "case_name": source.get("case_name"),
                "court": source.get("court"),
                "decision_date": source.get("decision_date")
            }
        
        return citation
    
    def generate_answer(self, query: str, context: str, 
                       sources: List[Dict]) -> GeneratedAnswer:
        """
        Generate a grounded answer based on query and retrieved context.
        
        Args:
            query: User's question
            context: Retrieved document context
            sources: List of source documents with metadata
            
        Returns:
            GeneratedAnswer object
        """
        query_type = self._detect_query_type(query)
        template = self.answer_templates[query_type]["template"]
        
        # Extract key information
        key_info = self._extract_key_info(context)
        
        # Generate answer content based on query type
        answer_content = self._synthesize_answer(query, context, key_info, query_type)
        
        # Generate citations
        citations = []
        for i, source in enumerate(sources[:5]):  # Limit to top 5 sources
            score = source.get("score", 0.5)
            citation = self._generate_citation(source, score)
            citations.append(citation)
        
        # Calculate confidence score
        confidence = self._calculate_confidence(sources, context, answer_content)
        
        answer = GeneratedAnswer(
            id=f"ans_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            query=query,
            answer=answer_content,
            confidence_score=confidence,
            citations=citations,
            generated_at=datetime.utcnow().isoformat(),
            model_used="rule_based"
        )
        
        self.generation_history.append(answer)
        return answer
    
    def _synthesize_answer(self, query: str, context: str, 
                          key_info: Dict, query_type: str) -> str:
        """Synthesize answer from extracted information."""
        
        if query_type == "contract_query":
            return self._synthesize_contract_answer(query, context, key_info)
        elif query_type == "precedent_query":
            return self._synthesize_precedent_answer(query, context, key_info)
        elif query_type == "compliance_query":
            return self._synthesize_compliance_answer(query, context, key_info)
        else:
            return self._synthesize_general_answer(query, context, key_info)
    
    def _synthesize_contract_answer(self, query: str, context: str, 
                                   key_info: Dict) -> str:
        """Synthesize answer for contract-related queries."""
        parts = []
        
        if key_info["parties"]:
            parts.append(f"The contract involves parties: {', '.join(key_info['parties'])}.")
        
        if key_info["dates"]:
            parts.append(f"Relevant dates include: {', '.join(key_info['dates'])}.")
        
        # Look for specific contract terms
        query_lower = query.lower()
        
        if "payment" in query_lower:
            if "payment" in context.lower():
                parts.append("The contract contains payment terms. Based on the retrieved documents, payment obligations are specified.")
        
        if "termination" in query_lower:
            if "termination" in context.lower():
                parts.append("Termination clauses are present in the contract. Either party may terminate under specified conditions.")
        
        if "liability" in query_lower:
            if "liability" in context.lower():
                parts.append("Liability limitations are defined in the contract terms.")
        
        if not parts:
            parts.append("Based on the contract documents retrieved, the relevant terms address your query. Please review the cited sources for detailed information.")
        
        return " ".join(parts)
    
    def _synthesize_precedent_answer(self, query: str, context: str,
                                    key_info: Dict) -> str:
        """Synthesize answer for precedent-related queries."""
        parts = []
        
        parts.append("Legal precedents relevant to your query have been identified.")
        
        if "court" in context.lower():
            parts.append("The cited cases provide guidance on the legal principles involved.")
        
        if key_info["dates"]:
            parts.append(f"These precedents date from {min(key_info['dates'])} onwards.")
        
        parts.append("Review the cited case summaries for specific holdings and reasoning.")
        
        return " ".join(parts)
    
    def _synthesize_compliance_answer(self, query: str, context: str,
                                     key_info: Dict) -> str:
        """Synthesize answer for compliance-related queries."""
        parts = []
        
        parts.append("Based on compliance requirements found in the documents:")
        
        if key_info["obligations"]:
            parts.append(f"Key obligations include: {', '.join(list(set(key_info['obligations']))[:3])}.")
        
        parts.append("Ensure all regulatory requirements are met according to the documented policies.")
        
        return " ".join(parts)
    
    def _synthesize_general_answer(self, query: str, context: str,
                                  key_info: Dict) -> str:
        """Synthesize answer for general queries."""
        parts = []
        
        if context:
            parts.append("Based on the available documents, relevant information has been found.")
            
            if key_info["parties"]:
                parts.append(f"The documents reference: {', '.join(key_info['parties'][:3])}.")
            
            parts.append("Please see the cited sources for complete information.")
        else:
            parts.append("Limited information was found in the available documents. Consider refining your query or consulting additional sources.")
        
        return " ".join(parts)
    
    def _calculate_confidence(self, sources: List[Dict], context: str,
                             answer: str) -> float:
        """Calculate confidence score for the generated answer."""
        if not sources:
            return 0.1
        
        # Base confidence on source quality
        avg_score = sum(s.get("score", 0) for s in sources) / len(sources)
        
        # Adjust based on context length
        context_factor = min(len(context) / 500, 1.0) * 0.2
        
        # Adjust based on answer length (not too short)
        answer_factor = min(len(answer) / 100, 1.0) * 0.2
        
        confidence = avg_score * 0.6 + context_factor + answer_factor
        
        return min(max(confidence, 0.0), 1.0)
    
    def get_answer(self, answer_id: str) -> Optional[GeneratedAnswer]:
        """Retrieve a generated answer by ID."""
        for ans in self.generation_history:
            if ans.id == answer_id:
                return ans
        return None
    
    def get_statistics(self) -> Dict:
        """Get generation statistics."""
        if not self.generation_history:
            return {"total_answers": 0}
        
        avg_confidence = sum(a.confidence_score for a in self.generation_history) / len(self.generation_history)
        
        return {
            "total_answers": len(self.generation_history),
            "average_confidence": avg_confidence,
            "model_used": "rule_based"
        }


class AnswerFormatter:
    """Formats generated answers for different output formats."""
    
    @staticmethod
    def format_markdown(answer: GeneratedAnswer) -> str:
        """Format answer as Markdown."""
        output = []
        output.append(f"# Answer\n")
        output.append(f"**Query**: {answer.query}\n")
        output.append(f"**Confidence**: {answer.confidence_score:.2%}\n")
        output.append(f"**Generated**: {answer.generated_at}\n\n")
        output.append(f"## Response\n\n{answer.answer}\n\n")
        
        if answer.citations:
            output.append("## Sources\n")
            for i, citation in enumerate(answer.citations, 1):
                output.append(f"**[{i}]** Source: {citation['source_id']}")
                output.append(f"   Type: {citation['source_type']}")
                output.append(f"   Relevance: {citation['relevance_score']:.2%}")
                output.append(f"   Excerpt: {citation['excerpt'][:100]}...\n")
        
        return "\n".join(output)
    
    @staticmethod
    def format_json(answer: GeneratedAnswer) -> str:
        """Format answer as JSON."""
        return json.dumps(asdict(answer), indent=2)
    
    @staticmethod
    def format_plain(answer: GeneratedAnswer) -> str:
        """Format answer as plain text."""
        output = []
        output.append(f"Query: {answer.query}")
        output.append(f"Confidence: {answer.confidence_score:.2%}")
        output.append("")
        output.append(answer.answer)
        output.append("")
        
        if answer.citations:
            output.append("Sources:")
            for i, citation in enumerate(answer.citations, 1):
                output.append(f"  [{i}] {citation['source_id']} ({citation['source_type']})")
        
        return "\n".join(output)


if __name__ == "__main__":
    # Example usage
    generator = RuleBasedAnswerGenerator()
    
    # Sample query and context
    query = "What are the payment terms in the service agreement?"
    context = """
    Service Agreement between Acme Corp and TechStart Inc.
    Payment Terms: Payment shall be due within thirty (30) days of invoice receipt.
    Effective Date: 2024-01-15
    """
    
    sources = [
        {
            "id": "CTR-12345",
            "type": "contract",
            "contract_type": "Service Agreement",
            "parties": ["Acme Corp", "TechStart Inc"],
            "content": "Payment shall be due within thirty (30) days...",
            "score": 0.85
        }
    ]
    
    answer = generator.generate_answer(query, context, sources)
    
    print(AnswerFormatter.format_markdown(answer))
    print(f"\nStatistics: {generator.get_statistics()}")
