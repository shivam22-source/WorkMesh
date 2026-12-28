"""Enterprise domain acronym and synonym expansion for lexical retrieval."""

import re
from typing import Dict, Set

# Domain-specific abbreviation to expanded synonyms mapping
ENTERPRISE_ACRONYM_MAP: Dict[str, Set[str]] = {
    "pr": {"pull request"},
    "prs": {"pull requests"},
    "jwt": {"token", "authentication"},
    "k8s": {"kubernetes"},
    "acl": {"permissions", "access control"},
    "acls": {"permissions", "access control"},
    "db": {"database"},
    "repo": {"repository"},
    "repos": {"repositories"},
    "auth": {"authentication", "authorization"},
    "worker": {"employee", "staff"},
    "workers": {"employees", "employee", "staff"},
    "pay": {"salary", "compensation"},
    "incident": {"outage", "sev1", "rca"},
    "outage": {"incident", "sev1"},
}

COMMON_TYPO_MAP: Dict[str, str] = {
    "salery": "salary",
    "sallary": "salary",
    "salry": "salary",
    "sallaries": "salaries",
    "saleries": "salaries",
    "employe": "employee",
    "employes": "employees",
    "budeget": "budget",
    "bugdet": "budget",
    "secuity": "security",
    "securty": "security",
    "onbording": "onboarding",
    "pheonix": "phoenix",
}


def expand_query_terms(query: str) -> str:
    """Expand enterprise technical acronyms and correct common typos for higher lexical recall.

    Preserves original query tokens while normalizing known misspellings and appending synonyms.
    """
    if not query or not query.strip():
        return query

    normalized = query
    tokens = re.findall(r"\b[\w-]+\b", query)
    expansions: Set[str] = set()

    for token in tokens:
        lower_token = token.lower()
        if lower_token in COMMON_TYPO_MAP:
            corrected = COMMON_TYPO_MAP[lower_token]
            normalized = re.sub(rf"\b{re.escape(token)}\b", corrected, normalized, count=1)
            lower_token = corrected
        if lower_token in ENTERPRISE_ACRONYM_MAP:
            expansions.update(ENTERPRISE_ACRONYM_MAP[lower_token])

    if not expansions:
        return normalized

    expanded_tail = " ".join(sorted(expansions))
    return f"{normalized} {expanded_tail}"
