"""
api/github_api.py — GitHub API file fetcher
"""
import requests
from urllib.parse import urlparse

def normalize_github_repo_url(repo_url: str) -> tuple[str, str]:
    """
    Extract and normalize (owner, repo) from a GitHub repository URL.
    Handles trailing slashes, .git suffixes, and subpath URLs like /tree/main.
    """
    parsed = urlparse((repo_url or "").strip())
    if parsed.netloc and parsed.netloc.lower() not in ("github.com", "www.github.com"):
        raise ValueError("Invalid GitHub Repository URL")

    path_parts = [part for part in parsed.path.strip('/').split('/') if part]
    if len(path_parts) < 2:
        raise ValueError("Invalid GitHub Repository URL")

    owner = path_parts[0]
    repo = path_parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo:
        raise ValueError("Invalid GitHub Repository URL")

    return owner, repo


def get_github_file(repo_url: str, file_path: str) -> str:
    """
    Fetches the raw contents of a file from a public GitHub repository.
    """
    owner, repo = normalize_github_repo_url(repo_url)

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
