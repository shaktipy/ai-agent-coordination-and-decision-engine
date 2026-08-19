"""
api/github_mcp.py — GitHub MCP Client integration
"""
import requests
from urllib.parse import urlparse

def get_github_file(repo_url: str, file_path: str) -> str:
    """
    Fetches the raw contents of a file from a GitHub repository.
    Simulates an MCP tool call to `@modelcontextprotocol/server-github` `get_file_contents`.
    """
    # Parse repo url: https://github.com/shaktipy/ai-agent-coordination-and-decision-engine
    path_parts = urlparse(repo_url).path.strip('/').split('/')
    if len(path_parts) >= 2:
        owner = path_parts[0]
        repo = path_parts[1]
    else:
        raise ValueError("Invalid GitHub Repository URL")

    # Construct raw URL (assuming main branch for simplicity)
    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/main/{file_path}"
    
    response = requests.get(raw_url)
    if response.status_code == 200:
        return response.text
    elif response.status_code == 404:
        # try master branch
        raw_url_master = f"https://raw.githubusercontent.com/{owner}/{repo}/master/{file_path}"
        response_master = requests.get(raw_url_master)
        if response_master.status_code == 200:
            return response_master.text
        raise ValueError(f"File not found in main or master branches: {file_path}")
    else:
        raise ValueError(f"Failed to fetch file from GitHub. Status code: {response.status_code}")
