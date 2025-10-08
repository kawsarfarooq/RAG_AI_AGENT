# 🧠 AI RAG Agent: Local-First AI with Persistent Memory

A production-ready Retrieval-Augmented Generation (RAG) agent that combines local document search with intelligent conversation memory. Built for developers who want AI assistance without compromising data privacy or relying on external knowledge bases.

## 🌟 Why This Project?

While most AI assistants use pre-trained world knowledge, this agent takes a different approach: **it only knows what you teach it**. Whether through conversation or local documents, the system builds its understanding exclusively from your input—making it ideal for sensitive data, proprietary information, or personalized use cases.

## ✨ Key Features

### 🔒 Privacy-First Architecture
- **Local Embeddings**: All document processing happens offline using sentence-transformers
- **No External Knowledge**: This AI Agent never uses pre-trained world facts or external APIs for knowledge
- **Persistent Local Storage**: Everything stays on local machine

### 💭 Intelligent Memory System
- **Conversation Memory**: Automatically remembers facts, preferences, and context from your chats
- **Smart Fact Extraction**: Identifies and stores key information from natural conversation
- **Multi-session Persistence**: Remembers everything across restarts
- **Flexible Recall**: Search and query your remembered information naturally

### 📚 Powerful Document Intelligence
- **Multi-Format Support**: PDF, TXT, and Markdown files
- **Automatic Indexing**: Simply add files to the `data` folder
- **Semantic Search**: Find relevant information across all your documents
- **Source Attribution**: Always see which documents provided answers

### 🛠️ Developer Experience
- **Clean CLI Interface**: Beautiful terminal interface with Rich formatting
- **Easy Configuration**: Environment-based setup with sensible defaults
- **Comprehensive Commands**: Built-in memory management and search tools
- **API Flexibility**: Uses Moonshot AI for chat (easily swappable)

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip package manager
- Moonshot AI API key (for chat functionality)

### Installation

1. **Clone and setup**:
```bash
git clone <your-repo-url>
cd moonshot-rag-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
