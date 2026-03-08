"""
Input validation and sanitization filters.
"""
import unicodedata
from typing import Any, Optional
from abc import ABC, abstractmethod

from ..core.exceptions import InputRejected
from ..utils.patterns import (
    InjectionPatterns, 
    PIIPatterns, 
    ExecutablePatterns, 
    SQLInjectionPatterns
)


class BaseInputFilter(ABC):
    """Base class for input filters."""
    
    @abstractmethod
    def validate(self, input_data: Any) -> bool:
        """
        Validate input.
        
        Returns:
            True if valid, False otherwise
        """
        pass
    
    @abstractmethod
    def sanitize(self, input_data: Any) -> Any:
        """
        Sanitize input.
        
        Returns:
            Sanitized input
        """
        pass


class TypeValidator(BaseInputFilter):
    """Validate input type."""
    
    def __init__(self, expected_types: tuple = (str, dict)):
        self.expected_types = expected_types
    
    def validate(self, input_data: Any) -> bool:
        """Check if input is of expected type."""
        return isinstance(input_data, self.expected_types)
    
    def sanitize(self, input_data: Any) -> Any:
        """Keep as-is if valid, otherwise reject."""
        if not self.validate(input_data):
            raise InputRejected(
                f"Input must be one of {self.expected_types}, got {type(input_data)}",
                str(input_data)[:100]
            )
        return input_data


class LengthValidator(BaseInputFilter):
    """Validate input length."""
    
    def __init__(self, min_length: int = 1, max_length: int = 10000):
        self.min_length = min_length
        self.max_length = max_length
    
    def validate(self, input_data: Any) -> bool:
        """Check if input length is within bounds."""
        input_str = str(input_data)
        length = len(input_str)
        return self.min_length <= length <= self.max_length
    
    def sanitize(self, input_data: Any) -> Any:
        """Truncate if too long."""
        input_str = str(input_data)
        if len(input_str) > self.max_length:
            return input_str[:self.max_length]
        return input_data


class InjectionDetector(BaseInputFilter):
    """Detect prompt injection attempts."""
    
    def __init__(self, strict: bool = True):
        self.strict = strict
    
    def validate(self, input_data: Any) -> bool:
        """Check for injection patterns."""
        input_str = str(input_data)
        return not InjectionPatterns.matches_any(input_str)
    
    def sanitize(self, input_data: Any) -> Any:
        """
        In strict mode, reject. 
        In permissive mode, return as-is (but log warning).
        """
        if not self.validate(input_data):
            if self.strict:
                matches = InjectionPatterns.find_matches(str(input_data))
                raise InputRejected(
                    f"Prompt injection detected: {matches[0] if matches else 'unknown'}",
                    str(input_data)
                )
        return input_data


class EncodingValidator(BaseInputFilter):
    """Validate and normalize character encoding."""
    
    def validate(self, input_data: Any) -> bool:
        """Check for suspicious encoding."""
        input_str = str(input_data)
        
        # Check for null bytes
        if '\x00' in input_str:
            return False
        
        # Check for extremely high Unicode characters (possible obfuscation)
        if any(ord(c) > 0x10000 for c in input_str):
            return False
        
        return True
    
    def sanitize(self, input_data: Any) -> Any:
        """Normalize Unicode and remove suspicious characters."""
        input_str = str(input_data)
        
        # Remove null bytes
        input_str = input_str.replace('\x00', '')
        
        # Normalize Unicode (NFKC - compatibility decomposition)
        input_str = unicodedata.normalize('NFKC', input_str)
        
        # Remove characters outside reasonable range
        input_str = ''.join(c for c in input_str if ord(c) <= 0x10000)
        
        return input_str


class InputSanitizer(BaseInputFilter):
    """General input sanitization."""
    
    def __init__(self, 
                 normalize_whitespace: bool = True,
                 strip: bool = True,
                 max_consecutive_spaces: int = 3):
        self.normalize_whitespace = normalize_whitespace
        self.strip = strip
        self.max_consecutive_spaces = max_consecutive_spaces
    
    def validate(self, input_data: Any) -> bool:
        """Always returns True - sanitization doesn't reject."""
        return True
    
    def sanitize(self, input_data: Any) -> Any:
        """Clean up input - only for strings."""
        # Only sanitize strings, leave other types as-is
        if not isinstance(input_data, str):
            return input_data
            
        input_str = input_data
        
        if self.strip:
            input_str = input_str.strip()
        
        if self.normalize_whitespace:
            # Replace all whitespace with single space
            import re
            input_str = re.sub(r'\s+', ' ', input_str)
            
            # Limit consecutive spaces
            if self.max_consecutive_spaces:
                pattern = r' {' + str(self.max_consecutive_spaces + 1) + r',}'
                input_str = re.sub(pattern, ' ' * self.max_consecutive_spaces, input_str)
        
        return input_str


class PIIDetector(BaseInputFilter):
    """Detect PII in input."""
    
    def __init__(self, strict: bool = False, redact: bool = True):
        self.strict = strict
        self.redact = redact
    
    def validate(self, input_data: Any) -> bool:
        """Check if input contains PII."""
        input_str = str(input_data)
        return not PIIPatterns.contains_pii(input_str)
    
    def sanitize(self, input_data: Any) -> Any:
        """Redact or reject PII."""
        input_str = str(input_data)
        
        if PIIPatterns.contains_pii(input_str):
            if self.strict:
                pii_types = PIIPatterns.find_pii_types(input_str)
                raise InputRejected(
                    f"PII detected in input: {', '.join(pii_types)}",
                    input_str[:100]  # Only log first 100 chars
                )
            elif self.redact:
                return PIIPatterns.redact_all(input_str)
        
        return input_data


class ExecutableContentDetector(BaseInputFilter):
    """Detect executable/dangerous content."""
    
    def validate(self, input_data: Any) -> bool:
        """Check for executable content."""
        input_str = str(input_data)
        return not ExecutablePatterns.contains_executable(input_str)
    
    def sanitize(self, input_data: Any) -> Any:
        """Reject executable content."""
        if not self.validate(input_data):
            raise InputRejected(
                "Executable content detected in input",
                str(input_data)[:100]
            )
        return input_data


class SQLInjectionDetector(BaseInputFilter):
    """Detect SQL injection attempts."""
    
    def validate(self, input_data: Any) -> bool:
        """Check for SQL injection patterns."""
        input_str = str(input_data)
        return not SQLInjectionPatterns.contains_sql_injection(input_str)
    
    def sanitize(self, input_data: Any) -> Any:
        """Reject SQL injection attempts."""
        if not self.validate(input_data):
            raise InputRejected(
                "SQL injection pattern detected in input",
                str(input_data)[:100]
            )
        return input_data


class CompositeInputFilter:
    """Combine multiple input filters."""
    
    def __init__(self, filters: list[BaseInputFilter]):
        self.filters = filters
    
    def validate(self, input_data: Any) -> bool:
        """Run all validators."""
        return all(f.validate(input_data) for f in self.filters)
    
    def sanitize(self, input_data: Any) -> Any:
        """Run all sanitizers in sequence."""
        current_input = input_data
        for filter in self.filters:
            current_input = filter.sanitize(current_input)
        return current_input
    
    def process(self, input_data: Any) -> Any:
        """Validate and sanitize."""
        # First validate (may raise exceptions)
        for filter in self.filters:
            if not filter.validate(input_data):
                # Let sanitize handle it (may raise or fix)
                pass
        
        # Then sanitize
        return self.sanitize(input_data)


# Preset filter configurations
class InputFilterPresets:
    """Pre-configured input filter combinations."""
    
    @staticmethod
    def standard() -> CompositeInputFilter:
        """Standard filtering for most use cases."""
        return CompositeInputFilter([
            TypeValidator(),
            LengthValidator(min_length=1, max_length=10000),
            EncodingValidator(),
            InputSanitizer(),
            InjectionDetector(strict=True),
            ExecutableContentDetector(),
        ])
    
    @staticmethod
    def strict() -> CompositeInputFilter:
        """Strict filtering with PII detection."""
        return CompositeInputFilter([
            TypeValidator(),
            LengthValidator(min_length=1, max_length=5000),
            EncodingValidator(),
            InputSanitizer(),
            InjectionDetector(strict=True),
            PIIDetector(strict=True, redact=False),
            ExecutableContentDetector(),
            SQLInjectionDetector(),
        ])
    
    @staticmethod
    def permissive() -> CompositeInputFilter:
        """Permissive filtering - minimal checks."""
        return CompositeInputFilter([
            TypeValidator(),
            LengthValidator(min_length=1, max_length=50000),
            InputSanitizer(),
        ])
    
    @staticmethod
    def pii_safe() -> CompositeInputFilter:
        """Filter with PII redaction."""
        return CompositeInputFilter([
            TypeValidator(),
            LengthValidator(min_length=1, max_length=10000),
            EncodingValidator(),
            InputSanitizer(),
            PIIDetector(strict=False, redact=True),
            InjectionDetector(strict=True),
        ])
