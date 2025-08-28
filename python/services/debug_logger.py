import os
import json
import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

@dataclass
class AIRequestLog:
    timestamp: str
    method: str
    model: str
    input_messages: List[Dict[str, Any]]
    response_content: str
    response_metadata: Dict[str, Any]
    error: Optional[str] = None

@dataclass
class WebSearchLog:
    timestamp: str
    business_name: str
    search_query: str
    snippets: List[Dict[str, Any]]

class DebugLogger:
    def __init__(self, session_id: str, query: str):
        self.session_id = session_id
        self.query = query
        self.requests: List[AIRequestLog] = []
        self.web_searches: List[WebSearchLog] = []
        self.debug_logs_dir = "/Users/saalik/Documents/Projects/PlaceFindAI/debug_logs"
        
        # Ensure debug_logs directory exists
        os.makedirs(self.debug_logs_dir, exist_ok=True)
    
    def log_ai_request(self, 
                      method: str,
                      model: str, 
                      input_messages: List[Dict[str, Any]],
                      response_content: str,
                      response_metadata: Dict[str, Any] = None,
                      error: str = None):
        """Log an AI API request and response"""
        log_entry = AIRequestLog(
            timestamp=datetime.datetime.now().isoformat(),
            method=method,
            model=model,
            input_messages=input_messages,
            response_content=response_content,
            response_metadata=response_metadata or {},
            error=error
        )
        self.requests.append(log_entry)
    
    def log_web_search(self, business_name: str, search_query: str, snippets: List[Dict[str, Any]]):
        """Log a web search and its results"""
        search_log = WebSearchLog(
            timestamp=datetime.datetime.now().isoformat(),
            business_name=business_name,
            search_query=search_query,
            snippets=snippets
        )
        self.web_searches.append(search_log)
    
    def save_session_log(self):
        """Save all AI requests and web searches for this session to a file"""
        if not self.requests and not self.web_searches:
            return
        
        filename = f"{self.session_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(self.debug_logs_dir, filename)
        
        session_data = {
            "session_id": self.session_id,
            "original_query": self.query,
            "timestamp": datetime.datetime.now().isoformat(),
            "total_requests": len(self.requests),
            "total_web_searches": len(self.web_searches),
            "requests": [asdict(req) for req in self.requests],
            "web_searches": [asdict(search) for search in self.web_searches]
        }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            print(f"📝 Debug log saved: {filepath}")
        except Exception as e:
            print(f"❌ Failed to save debug log: {e}")
    
    @classmethod
    def create_session_id(cls, query: str) -> str:
        """Create a unique session ID for a query"""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
        query_hash = hash(query) % 10000
        return f"query_{timestamp}_{query_hash:04d}"