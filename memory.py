
import json
import os
import re
from typing import Dict, Optional, List, Any
from datetime import datetime

MEMORY_PATH = os.getenv("MEMORY_PATH", "memory.json")

class MemoryStore:
    def __init__(self, path: Optional[str] = None):
        self.path = path or MEMORY_PATH
        self._data: Dict[str, Any] = {}
        self._conversation_history: List[Dict] = []
        self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._data = data.get("facts", {})
                    self._conversation_history = data.get("conversations", [])
            except Exception as e:
                print(f"⚠️ Failed to load memory: {e}")
                self._data = {}
                self._conversation_history = []
        else:
            self._data = {}
            self._conversation_history = []

    def _save(self):
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        try:
            data_to_save = {
                "facts": self._data,
                "conversations": self._conversation_history[-50:],  # Keep last 50 conversations
                "last_updated": datetime.now().isoformat()
            }
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data_to_save, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Failed to save memory: {e}")

    def remember_fact(self, key: str, value: str):
        """Remember a specific fact"""
        self._data[key.strip()] = {
            "value": value.strip(),
            "timestamp": datetime.now().isoformat()
        }
        self._save()

    def remember_conversation(self, user_input: str, assistant_response: str):
        """Remember a conversation exchange"""
        self._conversation_history.append({
            "user": user_input,
            "assistant": assistant_response,
            "timestamp": datetime.now().isoformat()
        })
        self._save()

    def extract_and_remember_facts(self, user_input: str, assistant_response: str):
        """Automatically extract facts from conversation and remember them"""
        # Remember the conversation
        self.remember_conversation(user_input, assistant_response)
        
        # Extract potential facts from user input
        facts = self._extract_facts_from_text(user_input)
        for key, value in facts.items():
            self.remember_fact(key, value)

    def _extract_facts_from_text(self, text: str) -> Dict[str, str]:
        """Extract potential facts from text using pattern matching"""
        facts = {}
        text_lower = text.lower()
        
        # Patterns for fact extraction
        patterns = [
            (r"my name is (\w+)", "user_name"),
            (r"i am (\w+)", "user_name"),
            (r"i'm (\w+)", "user_name"),
            (r"my friend(?:'s)? name is (\w+)", "friend_name"),
            (r"(\w+) is my friend", "friend_name"),
            (r"i live in (\w+(?:\s+\w+)*)", "user_location"),
            (r"i am from (\w+(?:\s+\w+)*)", "user_hometown"),
            (r"i work as (a\s+)?(\w+(?:\s+\w+)*)", "user_occupation"),
            (r"i study (\w+(?:\s+\w+)*)", "user_study"),
            (r"my favorite (\w+) is (\w+(?:\s+\w+)*)", "favorite_{}"),
        ]
        
        for pattern, key_template in patterns:
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                if "favorite" in key_template:
                    category = match.group(1)
                    value = match.group(2)
                    facts[f"favorite_{category}"] = value
                else:
                    value = match.group(1) if match.lastindex else match.group(0)
                    facts[key_template] = value
        
        # Also extract any "X is Y" patterns
        is_patterns = re.finditer(r"(\w+(?:\s+\w+)*) is (?:a\s+)?(\w+(?:\s+\w+)*)", text)
        for match in is_patterns:
            key = match.group(1).strip()
            value = match.group(2).strip()
            if key and value and len(key) < 50 and len(value) < 100:
                facts[key] = value
        
        return facts

    def forget(self, key: str):
        if key in self._data:
            del self._data[key]
            self._save()
            return True
        return False

    def get(self, key: str) -> Optional[str]:
        fact = self._data.get(key)
        return fact.get("value") if fact else None

    def as_text(self) -> str:
        if not self._data:
            return "(no remembered facts)"
        
        lines = []
        for key, fact_data in self._data.items():
            lines.append(f"- {key}: {fact_data['value']}")
        return "Remembered facts:\n" + "\n".join(lines)

    def get_conversation_context(self, max_exchanges: int = 10) -> str:
        """Get recent conversation context"""
        if not self._conversation_history:
            return "(no recent conversations)"
        
        recent = self._conversation_history[-max_exchanges:]
        lines = []
        for conv in recent:
            lines.append(f"User: {conv['user']}")
            lines.append(f"Assistant: {conv['assistant']}")
        return "Recent conversation:\n" + "\n".join(lines)

    def clear_all(self):
        self._data = {}
        self._conversation_history = []
        self._save()

    def search_memories(self, query: str) -> List[str]:
        """Search for memories containing the query"""
        results = []
        query_lower = query.lower()
        
        # Search in facts
        for key, fact_data in self._data.items():
            value = fact_data['value']
            if query_lower in key.lower() or query_lower in value.lower():
                results.append(f"{key}: {value}")
        
        # Search in conversations
        for conv in self._conversation_history[-20:]:  # Search recent conversations
            if query_lower in conv['user'].lower() or query_lower in conv['assistant'].lower():
                results.append(f"Conversation: User said '{conv['user']}'")
        
        return results

    def get_all_memories(self) -> Dict[str, str]:
        """Get all facts"""
        return {k: v['value'] for k, v in self._data.items()}

    def get_memory_summary(self) -> str:
        """Get a comprehensive memory summary"""
        facts_text = self.as_text()
        recent_conv = self.get_conversation_context(5)
        return f"{facts_text}\n\n{recent_conv}"
