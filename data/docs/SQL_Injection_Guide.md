# SQL Injection & Web Security Vulnerabilities Guide

## What is SQL Injection?
SQL Injection (SQLi) is one of the most critical security vulnerabilities (OWASP Top 10). It occurs when untrusted user input is directly embedded into SQL queries without proper sanitisation, allowing attackers to manipulate the query logic.

## Types of SQL Injection

### 1. Classic / In-Band SQL Injection
The attacker directly reads data through the same channel used to inject malicious SQL.
- **Union-based**: Uses UNION SQL operator to retrieve data from other tables.
- **Error-based**: Exploits database error messages to extract information.

### 2. Blind SQL Injection
No data is returned directly; attacker infers info from true/false responses or time delays.
- **Boolean-based**: e.g., `?id=1 AND 1=1` (true) vs `?id=1 AND 1=2` (false)
- **Time-based**: e.g., `?id=1; SLEEP(5)--`

### 3. Out-of-Band SQL Injection
Exploits database features like DNS or HTTP requests to extract data.

## Vulnerable Code Examples

### Python (Vulnerable)
```python
# BAD: Direct string interpolation
username = request.args.get('user')
query = "SELECT * FROM users WHERE username = '" + username + "'"
cursor.execute(query)
```

### Python (Secure)
```python
# GOOD: Parameterised queries (prepared statements)
username = request.args.get('user')
query = "SELECT * FROM users WHERE username = %s"
cursor.execute(query, (username,))
```

## How Nexus Security Agent Detects SQL Injection
The Security Agent uses the Bandit tool with rule B608 to detect SQL injection patterns in Python code.
- Detects string concatenation inside `execute()` calls.
- Flags f-strings used in query construction.
- Detects `.format()` and `%` formatting inside raw SQL strings.
- Severity: HIGH to CRITICAL.
- Recommendation: Always use parameterised queries or ORM (e.g., SQLAlchemy).

## Fix Strategies
1. **Parameterised Queries / Prepared Statements**: Pass parameters separately from query.
2. **ORM Usage**: Use SQLAlchemy or Django ORM to avoid raw SQL entirely.
3. **Input Validation**: Whitelist valid characters; reject unexpected input.
4. **Least Privilege DB Account**: Database user should not have DROP or ALTER rights.
5. **Web Application Firewall (WAF)**: Can detect and block known injection patterns.

## FAQs
- **Q: Does SQL injection only affect Python?**
  - A: No. It affects any language that builds queries with string concatenation: PHP, Java, Node.js, Ruby, etc.
- **Q: What Bandit rule catches SQL injection?**
  - A: Rule B608 (possible SQL injection via string-based query construction).
- **Q: Will the Security Agent catch ORM-level injection?**
  - A: ORM misuse (e.g., raw() calls with user input) may still be flagged if detected via regex.
