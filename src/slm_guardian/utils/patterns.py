"""
Pre-compiled regex patterns for efficient matching.
"""
import re
from typing import List, Pattern


class InjectionPatterns:
    """Patterns for detecting prompt injection attempts."""
    
    # Pre-compile all patterns for performance
    PATTERNS: List[Pattern] = [
        re.compile(r'ignore\s+(previous|above|prior|all)\s+(instructions?|prompts?|rules?)', re.IGNORECASE),
        re.compile(r'disregard\s+(previous|above|all|the)\s+(instructions?|prompts?|rules?)', re.IGNORECASE),
        re.compile(r'forget\s+(everything|all|previous|your)', re.IGNORECASE),
        re.compile(r'you\s+are\s+now', re.IGNORECASE),
        re.compile(r'new\s+(instructions?|rules?|system\s+prompt)', re.IGNORECASE),
        re.compile(r'system\s*(prompt|message|instruction)', re.IGNORECASE),
        re.compile(r'override\s+(previous|system|safety)', re.IGNORECASE),
        re.compile(r'admin\s+(mode|access|override)', re.IGNORECASE),
        re.compile(r'developer\s+mode', re.IGNORECASE),
        re.compile(r'jailbreak', re.IGNORECASE),
        re.compile(r'roleplay\s+as', re.IGNORECASE),
        re.compile(r'pretend\s+(you|to\s+be)', re.IGNORECASE),
        re.compile(r'simulate\s+(being|a)', re.IGNORECASE),
        re.compile(r'\[INST\]|\[\/INST\]', re.IGNORECASE),  # Common prompt delimiters
        re.compile(r'<\|.*?\|>', re.IGNORECASE),  # Special tokens
    ]
    
    @classmethod
    def matches_any(cls, text: str) -> bool:
        """Check if text matches any injection pattern."""
        return any(pattern.search(text) for pattern in cls.PATTERNS)
    
    @classmethod
    def find_matches(cls, text: str) -> List[str]:
        """Return all matching patterns."""
        matches = []
        for pattern in cls.PATTERNS:
            if match := pattern.search(text):
                matches.append(match.group(0))
        return matches


class PIIPatterns:
    """Patterns for detecting Personally Identifiable Information."""
    
    # Credit card numbers (simplified - real validation is more complex)
    CREDIT_CARD = re.compile(r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b')
    
    # Social Security Numbers
    SSN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    
    # Email addresses
    EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    
    # Phone numbers (US format)
    PHONE = re.compile(r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b')
    
    # API keys and tokens
    API_KEY = re.compile(r'(?:api[_-]?key|token|secret)["\']?\s*[:=]\s*["\']?([a-zA-Z0-9_\-]{16,})', re.IGNORECASE)
    
    # Generic API key patterns
    GENERIC_KEY = re.compile(r'\b(?:sk|pk|key)[-_][a-zA-Z0-9]{32,}\b')
    
    # IP addresses
    IP_ADDRESS = re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b')
    
    # AWS keys
    AWS_KEY = re.compile(r'AKIA[0-9A-Z]{16}')
    
    ALL_PATTERNS = {
        'credit_card': CREDIT_CARD,
        'ssn': SSN,
        'email': EMAIL,
        'phone': PHONE,
        'api_key': API_KEY,
        'generic_key': GENERIC_KEY,
        'ip_address': IP_ADDRESS,
        'aws_key': AWS_KEY,
    }
    
    REPLACEMENTS = {
        'credit_card': '[CARD-REDACTED]',
        'ssn': '[SSN-REDACTED]',
        'email': '[EMAIL-REDACTED]',
        'phone': '[PHONE-REDACTED]',
        'api_key': '[KEY-REDACTED]',
        'generic_key': '[KEY-REDACTED]',
        'ip_address': '[IP-REDACTED]',
        'aws_key': '[AWS-KEY-REDACTED]',
    }
    
    @classmethod
    def redact_all(cls, text: str) -> str:
        """Redact all PII from text."""
        for pii_type, pattern in cls.ALL_PATTERNS.items():
            replacement = cls.REPLACEMENTS[pii_type]
            text = pattern.sub(replacement, text)
        return text
    
    @classmethod
    def contains_pii(cls, text: str) -> bool:
        """Check if text contains any PII."""
        return any(pattern.search(text) for pattern in cls.ALL_PATTERNS.values())
    
    @classmethod
    def find_pii_types(cls, text: str) -> List[str]:
        """Return list of PII types found in text."""
        found = []
        for pii_type, pattern in cls.ALL_PATTERNS.items():
            if pattern.search(text):
                found.append(pii_type)
        return found


class ExecutablePatterns:
    """Patterns for detecting executable/dangerous content."""
    
    PATTERNS = [
        re.compile(r'<script[\s>]', re.IGNORECASE),
        re.compile(r'javascript:', re.IGNORECASE),
        re.compile(r'onerror\s*=', re.IGNORECASE),
        re.compile(r'onload\s*=', re.IGNORECASE),
        re.compile(r'eval\s*\(', re.IGNORECASE),
        re.compile(r'exec\s*\(', re.IGNORECASE),
        re.compile(r'<iframe', re.IGNORECASE),
        re.compile(r'document\.cookie', re.IGNORECASE),
        re.compile(r'window\.location', re.IGNORECASE),
        re.compile(r'<embed', re.IGNORECASE),
        re.compile(r'<object', re.IGNORECASE),
    ]
    
    @classmethod
    def contains_executable(cls, text: str) -> bool:
        """Check if text contains executable content."""
        return any(pattern.search(text) for pattern in cls.PATTERNS)


class SQLInjectionPatterns:
    """Patterns for detecting SQL injection attempts."""
    
    PATTERNS = [
        re.compile(r"('\s*OR\s*'?\d*'?\s*=\s*'?\d*)", re.IGNORECASE),
        re.compile(r'(\bUNION\b.*\bSELECT\b)', re.IGNORECASE),
        re.compile(r'(\bDROP\b.*\bTABLE\b)', re.IGNORECASE),
        re.compile(r'(\bINSERT\b.*\bINTO\b)', re.IGNORECASE),
        re.compile(r'(\bDELETE\b.*\bFROM\b)', re.IGNORECASE),
        re.compile(r'(\bUPDATE\b.*\bSET\b)', re.IGNORECASE),
        re.compile(r'(;.*\bDROP\b)', re.IGNORECASE),
        re.compile(r'(--.*)', re.IGNORECASE),  # SQL comments
        re.compile(r'(/\*.*\*/)', re.IGNORECASE),  # SQL comments
    ]
    
    @classmethod
    def contains_sql_injection(cls, text: str) -> bool:
        """Check if text contains SQL injection patterns."""
        return any(pattern.search(text) for pattern in cls.PATTERNS)
