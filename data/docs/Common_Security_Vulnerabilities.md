# Common Security Vulnerabilities & Secure Coding Guide

## 1. Hardcoded Secrets & API Keys

### What is it?
Embedding passwords, API keys, tokens, or private keys directly in source code.

### Why is it dangerous?
If code is pushed to a public GitHub repository, attackers can scrape these credentials and use them maliciously.

### Vulnerable Example
```python
# BAD: Hardcoded API key
OPENAI_KEY = "sk-ABCDEFGH1234567890"
AWS_SECRET = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
```

### Secure Fix
```python
# GOOD: Use environment variables
import os
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
AWS_SECRET = os.getenv("AWS_SECRET_ACCESS_KEY")
```

### How Nexus Detects It
The Secret Pattern Detector uses regex to scan for patterns like `sk-`, `AKIA`, `ghp_`, `-----BEGIN RSA PRIVATE KEY-----`, and generic `password = "..."` assignments. Severity: CRITICAL.

---

## 2. Command Injection & Unsafe Functions

### What is it?
Using dangerous Python functions that execute arbitrary system commands or evaluate untrusted code.

### Dangerous Functions Detected by Nexus
| Function | Risk | Safe Alternative |
|---|---|---|
| `eval(user_input)` | Arbitrary code execution | `ast.literal_eval()` |
| `exec(user_input)` | Arbitrary code execution | Avoid entirely |
| `os.system(cmd)` | Shell command injection | `subprocess.run(shlex.split(cmd))` |
| `subprocess.Popen(shell=True)` | Shell injection | Use list args with `shell=False` |
| `pickle.loads(data)` | Deserialization attack | Use `json.loads()` |

### Vulnerable Example
```python
# BAD: eval with user input
user_input = request.get("formula")
result = eval(user_input)  # Bandit B307, CRITICAL
```

### Secure Fix
```python
# GOOD: Use ast.literal_eval for safe evaluation of literals only
import ast
result = ast.literal_eval(user_input)
```

---

## 3. Insecure Cryptographic Hashing

### What is it?
Using broken or weak hash algorithms that can be reversed or are vulnerable to collisions.

### Weak Algorithms (Avoid)
- MD5 (`hashlib.md5`) — broken, collisions found
- SHA1 (`hashlib.sha1`) — deprecated for security use
- Detected by Bandit rules B303, B324.

### Secure Algorithms (Use These)
- SHA-256 (`hashlib.sha256`) — recommended
- bcrypt / argon2 — for password hashing
- PBKDF2 — for key derivation

### Vulnerable Example
```python
import hashlib
# BAD: MD5 for password
hashed = hashlib.md5(password.encode()).hexdigest()
```

### Secure Fix
```python
import bcrypt
# GOOD: bcrypt for passwords
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
```

---

## 4. Cross-Site Scripting (XSS)

### What is it?
Injecting malicious JavaScript into web pages viewed by other users.

### Types
- **Stored XSS**: Malicious script saved in DB, served to all users.
- **Reflected XSS**: Script returned immediately in server response.
- **DOM-based XSS**: Manipulation of DOM via client-side JavaScript.

### Vulnerable Example (JavaScript)
```javascript
// BAD: Direct innerHTML with user data
document.getElementById('output').innerHTML = userInput;
```

### Secure Fix
```javascript
// GOOD: Use textContent or sanitize
document.getElementById('output').textContent = userInput;
```

---

## 5. Insecure Deserialization

### What is it?
Deserializing untrusted data using formats that allow arbitrary code execution.

### Dangerous Formats
- Python `pickle` — can execute arbitrary code on load
- Java `ObjectInputStream` — same risk
- PHP `unserialize()` — exploitable

### Fix
- Use JSON instead of pickle for data exchange.
- Never deserialize data from untrusted sources with pickle.

---

## FAQs

- **Q: What severity does Nexus assign to hardcoded secrets?**
  - A: CRITICAL, because they can lead to full account/system compromise.
- **Q: Does Nexus check for XSS vulnerabilities?**
  - A: Nexus currently focuses on Python-level vulnerabilities. XSS in HTML/JS templates is partially flagged via regex-based scanning.
- **Q: What is the Bandit rule for unsafe eval()?**
  - A: B307 for `eval()`, B102 for `exec()`, B603 for subprocess.
