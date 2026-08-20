# Nexus Bot & RAG Engine Guide

## What is Nexus Bot?
Nexus Bot is the built-in AI assistant of the Enterprise Workflow Platform. It is powered by a Retrieval-Augmented Generation (RAG) engine that retrieves context from project documentation and uses the Gemini AI model to generate accurate, context-aware answers.

## How the RAG Engine Works

### Step 1 — Document Loading
On startup, the RAG engine (`api/rag_engine.py`) reads all `.md` and `.txt` files from the `data/docs/` directory and splits them into contextual chunks (sections based on `##` headings, ~250 words each).

### Step 2 — TF-IDF Retrieval
When a user asks a question, the engine:
1. Tokenises the query (splits into words, lowercases).
2. Scores each chunk using Term Frequency (TF) weighted scoring.
3. Adds an extra bonus (8.0 points) if the query keyword appears in the section header.
4. Returns the top 3 most relevant chunks.

### Step 3 — LLM Answer Generation
If a Gemini API key is configured:
- The retrieved chunks are used as context.
- Gemini 1.5 Flash generates a concise, markdown-formatted answer.
- If Gemini is unavailable, a structured fallback response is returned from the chunk text directly.

## How to Add New Documentation to Nexus Bot

To improve Nexus Bot's knowledge base, simply add `.md` or `.txt` files to the `data/docs/` folder:

1. Create a new file, e.g. `data/docs/My_Topic_Guide.md`
2. Use `##` headings to separate sections (this helps chunking).
3. Restart the backend server — the RAG engine will auto-reload.

### Recommended File Structure for New Docs
```markdown
# Title of Guide

## Section 1 — Overview
Brief description of the topic.

## Section 2 — Key Concepts
- Concept 1: Explanation
- Concept 2: Explanation

## FAQs
- Q: Question?
  - A: Answer.
```

## What Can Nexus Bot Answer?

Nexus Bot is trained on all files inside `data/docs/`. By default it knows about:

| Topic | File |
|---|---|
| Security tools (Bandit, Secret Detector, Unsafe Functions) | `Security_Tools_Doc.md` |
| SQL Injection vulnerabilities and fixes | `SQL_Injection_Guide.md` |
| Common security vulnerabilities (XSS, Injection, Hardcoded Keys) | `Common_Security_Vulnerabilities.md` |
| Code quality (Pylint, Naming Conventions, Docstrings) | `Code_Quality_Guide.md` |
| Performance (Cyclomatic Complexity, Radon, Nested Loops) | `Performance_Complexity_Guide.md` |
| Docs & Test coverage tools | `Doc_Test_Engine_Doc.md` |
| System architecture & agent workflow | `System_Architecture_Guide.md` |

## Tips for Getting Better Answers

- **Be specific**: Ask "What does Bandit rule B608 detect?" instead of "What about security?"
- **Use technical terms**: "Cyclomatic complexity", "PEP 8 naming", "SQL parameterised query"
- **Ask about fixes**: "How do I fix high complexity?" or "What is the safe alternative to eval()?"

## FAQs

- **Q: Why did Nexus Bot suggest Bandit for a SQL injection question?**
  - A: Bandit is the tool that detects SQL injection. Now with `SQL_Injection_Guide.md` added, the bot will give a richer, more detailed answer about SQL injection prevention techniques.
- **Q: Can Nexus Bot remember previous chat messages?**
  - A: No. Each question is answered independently. The bot does not have conversation memory.
- **Q: What happens if no relevant docs are found?**
  - A: The bot returns a friendly message listing topics it knows about.
