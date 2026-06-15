"""
Phase 6: Guided Deep-Dive and Research Memory

Implements conversation memory, follow-up suggestions, and research session tracking.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict, field
from collections import defaultdict


@dataclass
class SessionMessage:
    """A message in a research session."""
    id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: str
    metadata: Dict = field(default_factory=dict)


@dataclass
class ResearchSession:
    """A complete research session with conversation history."""
    id: str
    user_id: str
    topic: str
    messages: List[Dict]
    started_at: str
    last_activity: str
    status: str = "active"  # active, paused, completed
    tags: List[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class FollowUpSuggestion:
    """A suggested follow-up question."""
    id: str
    suggestion: str
    relevance_score: float
    rationale: str
    related_topics: List[str]


class ConversationMemory:
    """
    Manages conversation history and context for multi-turn interactions.
    
    Features:
    - Session management
    - Context window management
    - Message retrieval
    - Session summarization
    """
    
    def __init__(self, data_dir: str = "data/cache", max_context_length: int = 4000):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_file = self.data_dir / "sessions.json"
        
        self.sessions: Dict[str, ResearchSession] = {}
        self.max_context_length = max_context_length
        
        self._load_sessions()
    
    def _load_sessions(self):
        """Load sessions from disk."""
        if self.sessions_file.exists():
            with open(self.sessions_file, 'r') as f:
                data = json.load(f)
                for sess_data in data.get("sessions", []):
                    session = ResearchSession(**sess_data)
                    self.sessions[session.id] = session
            print(f"Loaded {len(self.sessions)} research sessions")
    
    def _save_sessions(self):
        """Save sessions to disk."""
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "sessions": [asdict(sess) for sess in self.sessions.values()]
        }
        with open(self.sessions_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID."""
        return f"SESSION-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
    
    def _generate_message_id(self) -> str:
        """Generate unique message ID."""
        return f"MSG-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
    
    def create_session(self, user_id: str, topic: str,
                       initial_query: str) -> ResearchSession:
        """
        Create a new research session.
        
        Args:
            user_id: User identifier
            topic: Session topic
            initial_query: First user query
            
        Returns:
            ResearchSession object
        """
        session_id = self._generate_session_id()
        now = datetime.utcnow().isoformat()
        
        initial_message = SessionMessage(
            id=self._generate_message_id(),
            role="user",
            content=initial_query,
            timestamp=now,
            metadata={"is_initial": True}
        )
        
        session = ResearchSession(
            id=session_id,
            user_id=user_id,
            topic=topic,
            messages=[asdict(initial_message)],
            started_at=now,
            last_activity=now,
            status="active"
        )
        
        self.sessions[session_id] = session
        self._save_sessions()
        
        print(f"Created session: {session_id} for user {user_id}")
        return session
    
    def add_message(self, session_id: str, role: str, 
                    content: str, metadata: Optional[Dict] = None) -> SessionMessage:
        """
        Add a message to an existing session.
        
        Args:
            session_id: Session identifier
            role: Message role ("user" or "assistant")
            content: Message content
            metadata: Optional metadata
            
        Returns:
            SessionMessage object
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.sessions[session_id]
        
        message = SessionMessage(
            id=self._generate_message_id(),
            role=role,
            content=content,
            timestamp=datetime.utcnow().isoformat(),
            metadata=metadata or {}
        )
        
        session.messages.append(asdict(message))
        session.last_activity = message.timestamp
        session.tags = self._extract_tags(session.messages)
        
        self._save_sessions()
        return message
    
    def get_session_context(self, session_id: str, 
                           max_tokens: Optional[int] = None) -> str:
        """
        Get conversation context for a session.
        
        Args:
            session_id: Session identifier
            max_tokens: Maximum context length (uses instance default if None)
            
        Returns:
            Formatted context string
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.sessions[session_id]
        max_len = max_tokens or self.max_context_length
        
        # Build context from recent messages
        context_parts = []
        current_length = 0
        
        # Process messages in reverse to get most recent first
        for msg in reversed(session.messages):
            msg_text = f"{msg['role']}: {msg['content']}"
            
            if current_length + len(msg_text) > max_len:
                break
            
            context_parts.insert(0, msg_text)
            current_length += len(msg_text)
        
        return "\n".join(context_parts)
    
    def _extract_tags(self, messages: List[Dict]) -> List[str]:
        """Extract topic tags from conversation messages."""
        # Simple keyword-based tag extraction
        keywords = {
            "contract": ["contract", "agreement", "terms", "clause"],
            "compliance": ["compliance", "regulation", "policy", "requirement"],
            "licensing": ["license", "intellectual property", "IP", "copyright"],
            "liability": ["liability", "damages", "indemnification", "risk"],
            "termination": ["termination", "cancel", "end", "expire"]
        }
        
        all_text = " ".join([m["content"].lower() for m in messages[-10:]])
        
        tags = []
        for tag, patterns in keywords.items():
            if any(pattern in all_text for pattern in patterns):
                tags.append(tag)
        
        return list(set(tags))
    
    def get_session_history(self, session_id: str) -> List[Dict]:
        """Get full message history for a session."""
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        return self.sessions[session_id].messages
    
    def close_session(self, session_id: str, summary: str = "") -> bool:
        """Mark a session as completed."""
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        session.status = "completed"
        session.summary = summary
        session.last_activity = datetime.utcnow().isoformat()
        
        self._save_sessions()
        return True
    
    def get_user_sessions(self, user_id: str) -> List[ResearchSession]:
        """Get all sessions for a user."""
        return [
            sess for sess in self.sessions.values()
            if sess.user_id == user_id
        ]
    
    def get_active_sessions(self) -> List[ResearchSession]:
        """Get all active sessions."""
        return [
            sess for sess in self.sessions.values()
            if sess.status == "active"
        ]
    
    def get_statistics(self) -> Dict:
        """Get conversation memory statistics."""
        status_counts = defaultdict(int)
        for sess in self.sessions.values():
            status_counts[sess.status] += 1
        
        total_messages = sum(len(sess.messages) for sess in self.sessions.values())
        
        return {
            "total_sessions": len(self.sessions),
            "total_messages": total_messages,
            "status_breakdown": dict(status_counts),
            "avg_messages_per_session": total_messages / len(self.sessions) if self.sessions else 0
        }


class FollowUpGenerator:
    """
    Generates relevant follow-up questions based on conversation context.
    """
    
    def __init__(self):
        self.suggestion_templates = self._load_templates()
    
    def _load_templates(self) -> Dict:
        """Load follow-up suggestion templates."""
        return {
            "contract": [
                "What are the termination conditions in this contract?",
                "Are there any liability limitations specified?",
                "What is the governing law for this agreement?",
                "Can you explain the payment terms in detail?",
                "What intellectual property rights are defined?"
            ],
            "compliance": [
                "What specific regulations apply to this situation?",
                "Are there any reporting requirements mentioned?",
                "What are the penalties for non-compliance?",
                "How often must compliance be verified?",
                "What documentation is required?"
            ],
            "licensing": [
                "What is the scope of the license granted?",
                "Are there any usage restrictions?",
                "What happens upon license expiration?",
                "Is the license transferable?",
                "What are the royalty or fee structures?"
            ],
            "general": [
                "Can you provide more details about this?",
                "What are the key implications?",
                "Are there any exceptions to consider?",
                "How does this compare to standard practice?",
                "What should I review next?"
            ]
        }
    
    def generate_suggestions(self, query: str, context: str,
                            num_suggestions: int = 3) -> List[FollowUpSuggestion]:
        """
        Generate follow-up question suggestions.
        
        Args:
            query: Original user query
            context: Retrieved document context
            num_suggestions: Number of suggestions to generate
            
        Returns:
            List of FollowUpSuggestion objects
        """
        # Detect topic
        topic = self._detect_topic(query, context)
        
        # Get relevant templates
        templates = self.suggestion_templates.get(topic, self.suggestion_templates["general"])
        
        # Select suggestions
        suggestions = []
        for i, template in enumerate(templates[:num_suggestions]):
            suggestion = FollowUpSuggestion(
                id=f"SUGGEST-{i+1}",
                suggestion=template,
                relevance_score=0.9 - (i * 0.1),
                rationale=f"Based on {topic} topic detected",
                related_topics=[topic]
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    def _detect_topic(self, query: str, context: str) -> str:
        """Detect the main topic from query and context."""
        text = (query + " " + context).lower()
        
        topic_keywords = {
            "contract": ["contract", "agreement", "parties", "terms"],
            "compliance": ["compliance", "regulation", "policy", "must"],
            "licensing": ["license", "intellectual property", "copyright", "patent"],
            "liability": ["liability", "damages", "indemnify", "responsibility"]
        }
        
        scores = {}
        for topic, keywords in topic_keywords.items():
            score = sum(1 for kw in keywords if kw in text)
            scores[topic] = score
        
        if not scores or max(scores.values()) == 0:
            return "general"
        
        return max(scores, key=scores.get)
    
    def generate_related_topics(self, current_topic: str) -> List[str]:
        """Generate related topics for exploration."""
        topic_relations = {
            "contract": ["licensing", "liability", "compliance", "termination"],
            "compliance": ["policy", "reporting", "audit", "risk"],
            "licensing": ["intellectual property", "contract", "royalties"],
            "liability": ["insurance", "indemnification", "risk", "damages"]
        }
        
        return topic_relations.get(current_topic, ["general"])


class ResearchSessionManager:
    """
    High-level manager for research sessions combining memory and suggestions.
    """
    
    def __init__(self, data_dir: str = "data/cache"):
        self.memory = ConversationMemory(data_dir)
        self.follow_up_generator = FollowUpGenerator()
    
    def start_research(self, user_id: str, query: str) -> Tuple[ResearchSession, List[FollowUpSuggestion]]:
        """
        Start a new research session.
        
        Args:
            user_id: User identifier
            query: Initial research query
            
        Returns:
            Tuple of (session, follow-up suggestions)
        """
        # Create session with topic extracted from query
        topic = self._extract_topic_from_query(query)
        session = self.memory.create_session(user_id, topic, query)
        
        # Generate initial follow-up suggestions
        suggestions = self.follow_up_generator.generate_suggestions(query, "")
        
        return session, suggestions
    
    def continue_research(self, session_id: str, user_query: str,
                         assistant_response: str,
                         retrieved_context: str = "") -> List[FollowUpSuggestion]:
        """
        Continue an existing research session.
        
        Args:
            session_id: Session identifier
            user_query: New user query
            assistant_response: Assistant's response
            retrieved_context: Context used for generating response
            
        Returns:
            Updated follow-up suggestions
        """
        # Add user message
        self.memory.add_message(session_id, "user", user_query)
        
        # Add assistant message
        self.memory.add_message(
            session_id, 
            "assistant", 
            assistant_response,
            metadata={"has_citations": True}
        )
        
        # Generate new follow-up suggestions
        context = self.memory.get_session_context(session_id)
        suggestions = self.follow_up_generator.generate_suggestions(
            user_query, 
            context + " " + retrieved_context
        )
        
        return suggestions
    
    def get_session_with_context(self, session_id: str) -> Dict:
        """Get complete session information with context."""
        if session_id not in self.memory.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.memory.sessions[session_id]
        context = self.memory.get_session_context(session_id)
        
        return {
            "session": asdict(session),
            "context": context,
            "tags": session.tags
        }
    
    def _extract_topic_from_query(self, query: str) -> str:
        """Extract topic from initial query."""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["contract", "agreement"]):
            return "contract"
        elif any(word in query_lower for word in ["compliance", "regulation"]):
            return "compliance"
        elif any(word in query_lower for word in ["license", "intellectual"]):
            return "licensing"
        else:
            return "general"
    
    def end_research(self, session_id: str) -> bool:
        """End a research session."""
        if session_id not in self.memory.sessions:
            return False
        
        session = self.memory.sessions[session_id]
        
        # Generate summary from conversation
        summary = self._generate_session_summary(session.messages)
        
        return self.memory.close_session(session_id, summary)
    
    def _generate_session_summary(self, messages: List[Dict]) -> str:
        """Generate a brief summary of the session."""
        if not messages:
            return "No conversation"
        
        user_queries = [m["content"] for m in messages if m["role"] == "user"]
        
        if len(user_queries) == 1:
            return f"Single query: {user_queries[0][:50]}..."
        else:
            return f"Multi-turn session with {len(user_queries)} queries"
    
    def get_statistics(self) -> Dict:
        """Get research session statistics."""
        return {
            "session_memory": self.memory.get_statistics(),
            "active_sessions": len(self.memory.get_active_sessions())
        }


if __name__ == "__main__":
    # Example usage
    manager = ResearchSessionManager()
    
    # Start new research session
    session, suggestions = manager.start_research(
        user_id="user_001",
        query="What are the payment terms in our service agreements?"
    )
    
    print(f"Session created: {session.id}")
    print(f"\nFollow-up suggestions:")
    for sug in suggestions:
        print(f"  - {sug.suggestion}")
    
    # Continue research
    new_suggestions = manager.continue_research(
        session_id=session.id,
        user_query="Are there any late payment penalties?",
        assistant_response="Yes, most agreements include late payment provisions...",
        retrieved_context="Payment terms include 30-day net with 1.5% monthly late fee"
    )
    
    print(f"\nUpdated suggestions:")
    for sug in new_suggestions:
        print(f"  - {sug.suggestion}")
    
    print(f"\nStatistics: {manager.get_statistics()}")
