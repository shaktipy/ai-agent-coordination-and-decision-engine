"""
agents/remediation.py — Agent responsible for fixing code based on selected categories
"""
import json
from typing import List, Dict, Any
from agents.utils.llm_factory import build_llm
from langchain_core.messages import SystemMessage, HumanMessage
from models.schemas import Finding

REMEDIATION_PROMPT = """You are an expert AI code remediation agent.
Your task is to take the provided source code and a list of specific issue findings, and apply fixes ONLY for the findings that match the requested categories.
Return the ENTIRE fixed source code.
Do not include markdown code block backticks (like ```python) in your final output, just return the raw source code.
Make sure to preserve original formatting, indentation, and unrelated comments.
If no findings match the requested categories, return the original code unmodified.
"""

class RemediationAgent:
    def __init__(self, provider: str = "groq", model: str = "llama-3.3-70b-versatile"):
        self.llm = build_llm(provider, model, 0.0)

    def remediate(self, code: str, findings: List[Dict[str, Any]], categories_to_fix: List[str]) -> str:
        # Filter findings based on selected categories
        filtered_findings = [f for f in findings if f.get("category") in categories_to_fix]
        
        if not filtered_findings:
            return code
            
        findings_text = json.dumps(filtered_findings, indent=2)
        
        prompt = f"""
Original Code:
{code}

Findings to fix:
{findings_text}

Please provide the corrected raw source code that fixes these specific issues. 
Ensure you ONLY fix the issues listed above. Do not wrap the code in markdown formatting block.
"""
        messages = [
            SystemMessage(content=REMEDIATION_PROMPT),
            HumanMessage(content=prompt)
        ]
        
        try:
            res = self.llm.invoke(messages)
            content = res.content.strip()
            # Strip markdown block if llm ignores instructions
            if content.startswith("```"):
                lines = content.split("\n")
                if lines[0].startswith("```"): lines = lines[1:]
                if lines[-1].startswith("```"): lines = lines[:-1]
                content = "\n".join(lines)
            return content
        except Exception as e:
            print(f"Remediation failed: {e}")
            return code
