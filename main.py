import os, logging, requests
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from memory import MemoryStore

# Disable telemetry/logs BEFORE importing vector (which imports Chroma)
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_TELEMETRY_ENABLED"] = "false"
os.environ["CHROMA_SENTRY_ENABLED"] = "false"
os.environ["SENTRY_DSN"] = ""
os.environ["CHROMA_OTEL_EXPORTER"] = "none"
os.environ["OTEL_SDK_DISABLED"] = "true"

logging.getLogger("chromadb.telemetry").setLevel(logging.ERROR)
logging.getLogger("chromadb").setLevel(logging.ERROR)
logging.getLogger("chromadb.query").setLevel(logging.ERROR)

from vector import retriever

load_dotenv()
console = Console()

# === Moonshot LLM config ===
MOONSHOT_API_KEY = os.getenv("MOONSHOT_API_KEY")
MOONSHOT_MODEL = os.getenv("MOONSHOT_MODEL", "moonshot-v1-8k")
MOONSHOT_BASE = os.getenv("MOONSHOT_BASE", "https://api.moonshot.cn/v1")

if not MOONSHOT_API_KEY:
    raise ValueError("MOONSHOT_API_KEY missing in .env")

history = []
mem = MemoryStore()

STRICT_SYSTEM_PROMPT = """You are a conversation-based assistant. You must follow these rules:

SOURCE RULES:
1. USE: Information from "Remembered Facts" (user told you previously)
2. USE: Information from "Retrieved Context" (user's local documents)  
3. NEVER USE: Your pre-trained knowledge, world facts, or external information

ANSWER RULES:
- If answer is in Remembered Facts or Retrieved Context: Provide the answer
- If answer is NOT available: Say "I don't have that information locally."
- You can use ANY information the user has provided in conversation
- Never use information from your training data

EXAMPLES:
✅ "Your name is Kasa" (if user told you)
✅ "The president is John Smith" (if user told you) 
✅ "France has great food" (if in documents)
❌ "The president is Emmanuel Macron" (external knowledge)
❌ "Paris is the capital of France" (external knowledge)"""

# ---------- Moonshot Chat Completions ----------
def moonshot_chat(messages, temperature=0.1) -> str:
    """
    messages: list[ {role: "system"|"user"|"assistant", content: "..."} ]
    """
    url = f"{MOONSHOT_BASE.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {MOONSHOT_API_KEY}", 
        "Content-Type": "application/json"
    }
    payload = {
        "model": MOONSHOT_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 1000
    }
    
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=120)
        if resp.status_code == 429:
            return "❌ Rate limit exceeded. Please wait a moment."
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        return f"❌ API Error: {str(e)}"
    except Exception as e:
        return f"❌ Unexpected error: {str(e)}"

def docs_to_context(docs) -> str:
    if not docs:
        return ""
    context_parts = []
    for i, d in enumerate(docs):
        source = d.metadata.get('source', 'unknown')
        content = d.page_content[:1500].strip()
        context_parts.append(f"[Document {i+1} from {source}]\n{content}")
    return "\n\n" + "\n\n".join(context_parts)

def build_history_text() -> str:
    return "\n".join(f"{t['role']}: {t['content']}" for t in history[-6:])

# ----- Smart Memory-based Q/A using LLM -----
def answer_from_memory_if_applicable(question: str) -> str | None:
    q = question.lower().strip()

    # Check if this is asking about remembered information
    all_memories = mem.get_all_memories()
    memory_summary = mem.get_memory_summary()
    
    # If we have memories, use LLM to answer but with STRICT rules
    if all_memories:
        
        memory_context = f"""Answer using ONLY these remembered facts from previous conversations.
If the answer is not here, return None.

Remembered Facts:
{memory_summary}

Question: {question}

Answer (ONLY from remembered facts above):"""

        messages = [
            {"role": "system", "content": "Answer using ONLY the provided remembered facts."},
            {"role": "user", "content": memory_context}
        ]
        
        try:
            answer = moonshot_chat(messages, temperature=0.1)
            if answer and answer.lower() not in ["none", "i don't know", "not available"]:
                return answer
        except Exception as e:
            console.print(f"[yellow]Memory query failed: {e}[/yellow]")

    return None

def maybe_handle_remember_command(user_input: str) -> bool:
    txt = user_input.strip()
    low = txt.lower()

    # Explicit remember commands
    if low.startswith("remember "):
        content = txt[9:].strip()
        
        if " is " in content.lower():
            parts = content.split(" is ", 1)
        elif " are " in content.lower():
            parts = content.split(" are ", 1)
        elif " = " in content:
            parts = content.split(" = ", 1)
        elif ":" in content:
            parts = content.split(":", 1)
        else:
            mem.remember_fact(f"fact_{len(mem.get_all_memories())}", content)
            console.print(Panel(f"✅ [green]Remembered fact:[/green] {content}", 
                              title="Memory Updated", style="green"))
            return True
        
        if len(parts) == 2:
            key = parts[0].strip()
            value = parts[1].strip()
            if key and value:
                mem.remember_fact(key, value)
                console.print(Panel(f"✅ [green]Remembered:[/green] {key} = {value}", 
                                  title="Memory Updated", style="green"))
                return True

    # Forget commands
    if low.startswith("forget "):
        key = low.replace("forget ", "").strip()
        if mem.forget(key):
            console.print(Panel(f"🗑️ [yellow]Forgot:[/yellow] {key}", 
                              title="Memory Updated", style="yellow"))
        else:
            console.print(Panel(f"❌ [red]Not found:[/red] {key}", 
                              title="Error", style="red"))
        return True

    # Clear all memory
    if low == "clear memory":
        mem.clear_all()
        console.print(Panel("🗑️ [yellow]All memory cleared[/yellow]", 
                          title="Memory Reset", style="yellow"))
        return True

    # Show memory
    if low in {"show memory", "what do you remember", "show all memory", "memory"}:
        memory_text = mem.get_memory_summary()
        console.print(Panel(memory_text, title="Memory Summary", style="blue"))
        return True

    # Search memory
    if low.startswith("search memory "):
        query = low.replace("search memory ", "").strip()
        results = mem.search_memories(query)
        if results:
            console.print(Panel("\n".join(results), title=f"Search Results for '{query}'", style="blue"))
        else:
            console.print(Panel(f"No memories found for '{query}'", title="Search Results", style="yellow"))
        return True

    return False

def is_personal_question(question: str) -> bool:
    """Check if this is a personal question that can use memory"""
    personal_keywords = [
        "my", "i ", "me", "mine", "your user", "you know me", "remember",
        "my name", "my friend", "my favorite", "i am", "i'm", "i live", "i work",
        "who am i", "what is my", "where do i", "what do i"
    ]
    q_lower = question.lower()
    return any(keyword in q_lower for keyword in personal_keywords)

def generate_answer(question: str, retrieved_context: str) -> str:
    # Get comprehensive memory context
    memory_summary = mem.get_memory_summary()
    
    payload = f"""INFORMATION SOURCES:

Remembered Facts (from our conversations):
{memory_summary}

Retrieved Documents (from local files):
{retrieved_context if retrieved_context.strip() else 'NO DOCUMENTS FOUND'}

Question: {question}

RULES:
- Use ANY information from Remembered Facts or Retrieved Documents
- If information is not available in either, say: "I don't have that information locally."
- Never use external knowledge or pre-trained information

Answer:"""

    messages = [
        {"role": "system", "content": STRICT_SYSTEM_PROMPT},
        {"role": "user", "content": payload},
    ]
    return moonshot_chat(messages)

def display_help():
    help_text = """
 **Conversation & RAG Based Agent**

**CORE PRINCIPLE:**
- ✅ **I remember everything you tell me**
- ✅ **I learn from your documents** 
- 🚫 **I don't use pre-trained world knowledge**

**WHAT I CAN DO:**
- Remember: "My name is Kasa" → "Your name is Kasa"
- Remember: "The president is John Smith" → "The president is John Smith"
- Learn from your local documents
- Answer based on our previous conversations

**WHAT I CANNOT DO:**
- Use external facts not provided by you
- Answer "Who is the president?" unless you told me
- Use world knowledge from training data

**Memory Commands:**
- `remember [fact] is [value]` - Explicitly remember
- `memory` - View remembered information  
- `search memory [query]` - Search memories
- `forget [key]` - Remove memory
- `clear memory` - Clear all

**System Commands:**
- `exit`, `quit`, or `q` - Exit
- `help` - Show this help
"""
    console.print(Panel(Markdown(help_text), title="Help Guide", style="cyan"))

def main():
    console.print(Panel(
        "[bold green]Conversation & RAG Based Agent[/bold green]\n"
        "[italic]I Learn From You - No Pre-Trained World Knowledge[/italic]",
        style="green"
    ))
    console.print("✅ [green]I remember everything you tell me[/green]")
    console.print("📚 [blue]I learn from your local documents[/blue]") 
    console.print("🚫 [yellow]I don't use external world knowledge[/yellow]")
    console.print("Type 'help' for commands, 'exit' to quit.\n")

    while True:
        try:
            q = input("🤔 You> ").strip()
            if not q:
                continue

            if q.lower() in {"exit", "quit", "q"}:
                console.print("👋 [yellow]Goodbye![/yellow]")
                break

            if q.lower() == "help":
                display_help()
                continue

            # 1) Handle memory commands
            if maybe_handle_remember_command(q):
                continue

            # 2) Try to answer from memory first
            direct = answer_from_memory_if_applicable(q)
            if direct is not None:
                history.append({"role": "user", "content": q})
                history.append({"role": "assistant", "content": direct})
                mem.extract_and_remember_facts(q, direct)
                console.print(Panel(Markdown(direct), title="🤖 Agent", style="green"))
                continue

            # 3) RAG retrieval + LLM answer
            with console.status("[bold green]Searching documents...", spinner="dots"):
                docs = retriever.invoke(q)
                ctx = docs_to_context(docs)
            
            if docs:
                console.print(f"📚 Found {len(docs)} relevant documents")
            else:
                console.print(f"📭 No documents found for this query")
            
            with console.status("[bold blue]Generating answer...", spinner="dots"):
                answer = generate_answer(q, ctx)

            history.append({"role": "user", "content": q})
            history.append({"role": "assistant", "content": answer})
            
            # Auto-remember conversations
            mem.extract_and_remember_facts(q, answer)
            
            console.print(Panel(
                Markdown(answer),
                title="🤖 Agent",
                style="green" if "don't have that information" not in answer else "yellow"
            ))

        except KeyboardInterrupt:
            console.print("\n🛑 [yellow]Interrupted. Use 'exit' to quit properly.[/yellow]")
        except Exception as e:
            console.print(Panel(f"❌ [red]Error: {str(e)}[/red]", title="System Error", style="red"))

if __name__ == "__main__":
    main()
