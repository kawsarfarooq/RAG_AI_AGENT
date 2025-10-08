# AI RAG Agent

A Retrieval-Augmented Generation (RAG) agent that integrates local document search with persistent conversation memory capabilities. The system operates exclusively on user-provided content, ensuring complete data privacy while delivering contextually relevant responses without external knowledge dependencies. This is specifically designed for developers who require AI assistance that maintains data sovereignty and eliminates reliance on external knowledge bases.

## Why This Project?

This solution diverges from traditional AI systems by implementing a zero-external-knowledge architecture. The agent's understanding is derived solely from local documents and approved conversational data, establishing an ideal framework for secure enterprise environments requiring strict data governance and proprietary knowledge management.

## Key Features

### Privacy-First Architecture
- **Local Embeddings**: All document processing happens offline using sentence-transformers
- **No External Knowledge**: This AI Agent never uses pre-trained world facts or external APIs for knowledge
- **Persistent Local Storage**: Everything stays on local/user machine

### Intelligent Memory System
- **Conversation Memory**: Automatically remembers facts, preferences, and context from user chats
- **Smart Fact Extraction**: Identifies and stores key information from natural conversation
- **Multi-session Persistence**: Remembers everything across restarts
- **Flexible Recall**: Search and query user remembered information naturally

### Powerful Document Intelligence
- **Multi-Format Support**: PDF, TXT, and Markdown files
- **Automatic Indexing**: Simply add files to the `data` folder
- **Semantic Search**: Find relevant information across all local documents
- **Source Attribution**: Always see which documents provided answers

### Developer Experience
- **Clean CLI Interface**: Beautiful terminal interface with Rich formatting
- **Easy Configuration**: Environment-based setup with sensible defaults
- **Comprehensive Commands**: Built-in memory management and search tools
- **API Flexibility**: Uses Moonshot AI for chat (easily swappable)

## Quick Start

### Prerequisites
- Python 3.8+
- pip package manager
- Moonshot AI API key (for chat functionality)

### Installation

1. **Clone and setup**:
```bash
git clone <your-repo-url>
cd rag-ai-agent
python -m venv venv
source venv/bin/activate # For Mac users
venv\Scripts\activate    # For Window users:
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt

```
3. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your Moonshot API key
```

4. **Add your documents:**
```bash
mkdir -p data
# Add PDF, TXT, or MD files to the data folder
```


5. **Run the agent:**
```bash
python main.py
```


The system will automatically index local documents on first launch and be ready for conversation.

## Configuration
**Environment Variables**

Create a ```.env``` file with:

```env
# Moonshot API Configuration
MOONSHOT_API_KEY=your_api_key_here
MOONSHOT_MODEL=moonshot-v1-8k
MOONSHOT_BASE=https://api.moonshot.cn/v1

# Application Settings
DATA_DIR=./data
CHROMA_DIR=./chroma_rag_db
TOP_K=5
MEMORY_PATH=./memory.json
```

**Adding Documents**
Place any supported files in the ```data``` directory:

- **PDFs**: Research papers, manuals, reports
- **Text files**: Notes, documentation, articles
- **Markdown**: Documentation, project notes

To re-index after adding new files:

```bash
rm -rf chroma_rag_db
python main.py
```

## Usage Examples
**Basic Interaction**
```text
You> My name is Kasa and I'm a new PhD student in China.
Agent> Nice to meet you, Kasa!

You> What's my name and where am I studying?
Agent> Your name is Kasa and you're studying in China.
**Document Queries**
```text
You> what do you know about Machine learning? give me a short one line summary
Agent> Machine learning involves training models to recognize new classes without forgetting old ones, as seen in few-shot class-incremental learning.
```
**Memory Management**
```text
You> remember my favorite programming language is Python
Agent> Remembered: favorite programming language = Python

You> search memory Python
Agent> Search Results:
       - favorite programming language: Python

You> show memory
Agent> Recent conversation: :
       - user_name: Kasa
       - Studying: PhD, China
       - favorite programming language: Python
```

## Architecture
**Core Components:**
- **Vector Store**: ChromaDB with local embeddings
- **Embeddings**: Sentence-transformers (all-MiniLM-L6-v2)
- **Document Processors**: PDF, TXT, and MD support via LangChain
- **Memory System**: JSON-based persistent storage with intelligent fact extraction
- **Chat Interface**: Moonshot AI API with strict local-knowledge enforcement

## Data Flow
1. **Document Ingestion**: Files → Text Extraction → Embedding → Vector Storage
2. **Query Processing**: Question → Embedding → Semantic Search → Context Assembly
3. **Response Generation**: Context + Memory + Question → LLM → Answer
4. **Memory Formation**: Conversation → Fact Extraction → Persistent Storage

## Development
**Project Structure**
```text
moonshot-rag-agent/
├── main.py              # CLI interface and core logic
├── vector.py            # Embeddings and document processing
├── memory.py            # Persistent memory system
├── requirements.txt     # Python dependencies
├── .env                 # Configuration (create from .env.example)
├── data/               # Document storage
├── chroma_rag_db/      # Vector database (auto-generated)
└── memory.json         # Memory storage (auto-generated)
```

**Key Dependencies:**
- **langchain-chroma**: Vector store management
- **sentence-transformers**: Local embeddings
- **pypdf**: PDF document processing
- **rich**: Terminal UI enhancements
- **requests**: API communication
