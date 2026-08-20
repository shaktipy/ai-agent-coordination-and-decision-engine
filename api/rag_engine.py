"""
api/rag_engine.py — RAG (Retrieval-Augmented Generation) Engine for Nexus Bot
"""

import os
import re
import math
from typing import List, Dict, Any

DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "docs")


class DocumentChunk:
    def __init__(self, doc_name: str, section: str, text: str):
        self.doc_name = doc_name
        self.section = section
        self.text = text
        self.tokens = self._tokenize(text)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r'\w+', text.lower())


class RAGEngine:
    def __init__(self, docs_dir: str = DOCS_DIR):
        self.docs_dir = docs_dir
        self.chunks: List[DocumentChunk] = []
        self.load_documents()

    def load_documents(self):
        """Loads markdown and text files from docs_dir and splits into contextual chunks."""
        self.chunks = []
        if not os.path.exists(self.docs_dir):
            os.makedirs(self.docs_dir, exist_ok=True)
            return

        for fname in os.listdir(self.docs_dir):
            fpath = os.path.join(self.docs_dir, fname)
            if fname.endswith(".md") or fname.endswith(".txt"):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        content = f.read()
                    self._parse_markdown_into_chunks(fname, content)
                except Exception as e:
                    print(f"Error loading {fname}: {e}")

        # Also fallback load PDFs if text isn't extracted
        for fname in os.listdir(self.docs_dir):
            if fname.endswith(".pdf"):
                md_fname = fname.replace(".pdf", ".md")
                if md_fname not in os.listdir(self.docs_dir):
                    self._parse_pdf_into_chunks(fname, os.path.join(self.docs_dir, fname))

    def _parse_markdown_into_chunks(self, doc_name: str, content: str):
        sections = re.split(r'\n(?=##?\s+)', content)
        for section in sections:
            section_clean = section.strip()
            if not section_clean:
                continue
            lines = section_clean.split("\n")
            header = lines[0].lstrip("#").strip() if lines else "General"
            body = "\n".join(lines[1:]).strip() if len(lines) > 1 else section_clean
            
            # Split large body into ~300 word chunks
            words = body.split()
            chunk_size = 250
            for i in range(0, max(1, len(words)), chunk_size):
                sub_text = " ".join(words[i:i+chunk_size])
                if sub_text:
                    full_chunk_text = f"Document: {doc_name}\nSection: {header}\nContent:\n{sub_text}"
                    self.chunks.append(DocumentChunk(doc_name, header, full_chunk_text))

    def _parse_pdf_into_chunks(self, doc_name: str, pdf_path: str):
        try:
            from reportlab.pdfgen import canvas
            # Simple fallback check
        except Exception:
            pass

    def retrieve(self, query: str, top_k: int = 3) -> List[DocumentChunk]:
        """Retrieves top_k chunks using TF-IDF / BM25 term frequency matching."""
        if not self.chunks:
            return []

        query_tokens = set(re.findall(r'\w+', query.lower()))
        scored_chunks = []

        for chunk in self.chunks:
            score = 0.0
            chunk_tokens = chunk.tokens

            for token in query_tokens:
                if len(token) <= 2:
                    continue  # skip short words
                freq = chunk_tokens.count(token)
                if freq > 0:
                    score += (1 + math.log(freq)) * 1.5
                    # Extra heavy weight if specific tool token is in header
                    if token in chunk.section.lower():
                        score += 8.0

            if score > 0:
                scored_chunks.append((score, chunk))

        scored_chunks.sort(key=lambda x: x[0], reverse=True)

        if not scored_chunks:
            return []

        # Check if the top chunk is a strong specific match for a single tool
        top_score, top_chunk = scored_chunks[0]
        specific_tool_keywords = ["bandit", "radon", "pylint", "secret", "unsafe", "docstring", "naming", "nested", "orchestrator", "aggregator"]
        
        is_specific_query = any(k in query.lower() for k in specific_tool_keywords)
        if is_specific_query:
            # Filter chunks to only keep those directly relevant to the queried tool
            filtered = [c for s, c in scored_chunks if any(k in query.lower() and (k in c.section.lower() or k in c.text.lower()) for k in specific_tool_keywords)]
            if filtered:
                return filtered[:1]

        return [chunk for score, chunk in scored_chunks[:top_k]]

    def answer_question(self, query: str) -> Dict[str, Any]:
        """Generates RAG response based on retrieved documentation chunks."""
        relevant_chunks = self.retrieve(query, top_k=3)
        sources = list(set([c.doc_name.replace(".md", ".pdf") for c in relevant_chunks]))

        if not relevant_chunks:
            return {
                "answer": "I am **Nexus Bot**, your AI Assistant. I didn't find exact tool documentation matching your question. You can ask me about **Bandit Security Scanner**, **Radon Complexity Tool**, **Pylint Code Analyzer**, **Docstring Coverage**, or **Multi-agent Decision Engine**!",
                "sources": [],
                "suggestions": [
                    "What tools are in the Security module?",
                    "How is Cyclomatic Complexity calculated?",
                    "What is the Bandit Security tool used for?",
                    "How does the Multi-Agent Aggregator work?"
                ]
            }

        # Build context
        context_str = "\n\n---\n\n".join([c.text for c in relevant_chunks])

        # Attempt to use Groq LLM for answer generation
        try:
            from langchain_groq import ChatGroq
            from langchain_core.messages import SystemMessage, HumanMessage
            groq_api_key = os.getenv("GROQ_API_KEY", "")
            groq_model   = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
            if groq_api_key:
                llm = ChatGroq(model=groq_model, groq_api_key=groq_api_key, temperature=0.0)
                messages = [
                    SystemMessage(content=(
                        "You are 'Nexus Bot', an expert AI assistant for the Enterprise Workflow Platform. "
                        "Answer ONLY the specific question asked. Do NOT mention unrelated tools or sections. "
                        "Be concise, direct, accurate, and format with clean markdown bullet points."
                    )),
                    HumanMessage(content=f"DOCUMENTATION CONTEXT:\n{context_str}\n\nUSER QUESTION:\n{query}\n\nNEXUS BOT ANSWER:")
                ]
                res = llm.invoke(messages)
                if res and res.content:
                    return {
                        "answer": res.content.strip(),
                        "sources": [],
                        "suggestions": self._generate_suggestions(query)
                    }
        except Exception as e:
            print(f"LLM generation fallback: {e}")

        # Intelligent structured fallback answer strictly for the relevant chunk(s)
        answer_parts = []

        for chunk in relevant_chunks:
            clean_text = chunk.text.replace(f"Document: {chunk.doc_name}\nSection: {chunk.section}\nContent:\n", "").strip()
            # Enforce clean line breaks before each bullet point item
            formatted_text = clean_text.replace(" - **", "\n- **").replace(" • **", "\n• **")
            
            # Remove numbering from section headers (e.g., "4. Security agent" -> "Security agent")
            clean_section = re.sub(r'^\d+\.\s*', '', chunk.section)
            answer_parts.append(f"### {clean_section}\n{formatted_text}")

        return {
            "answer": "\n\n".join(answer_parts),
            "sources": [],
            "suggestions": self._generate_suggestions(query)
        }



    def _generate_suggestions(self, query: str) -> List[str]:
        q_low = query.lower()
        if "security" in q_low or "bandit" in q_low or "secret" in q_low:
            return [
                "What is Bandit Security Tool?",
                "How does Secret Pattern Detector mask API keys?",
                "What are Unsafe Python Functions?",
                "How is Security Score calculated?"
            ]
        elif "radon" in q_low or "complexity" in q_low or "performance" in q_low:
            return [
                "What is Radon Complexity Rank A to F?",
                "How does Nested Loop Checker detect O(N^2)?",
                "What is a good Maintainability Index?",
                "How to fix high Cyclomatic Complexity?"
            ]
        elif "quality" in q_low or "pylint" in q_low or "naming" in q_low:
            return [
                "What does Pylint check?",
                "What naming convention is required for functions?",
                "How does Quality Reviewer Agent work?",
                "What is docstring coverage percentage?"
            ]
        else:
            return [
                "Explain the Master Orchestrator Engine",
                "How does the Aggregator compute Decision Score?",
                "How do I run a full Security & Quality audit?",
                "What report metrics are generated?"
            ]


# Singleton instance
rag_engine = RAGEngine()
