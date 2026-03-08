"""
Output validation and sanitization filters.
"""
import json
from typing import Any, Dict, Set, Optional, Callable
from abc import ABC, abstractmethod

from ..core.exceptions import OutputRejected, ValidationError
from ..utils.patterns import PIIPatterns, ExecutablePatterns


class BaseOutputFilter(ABC):
    """Base class for output filters."""
    
    @abstractmethod
    def validate(self, output_data: Any) -> bool:
        """
        Validate output.
        
        Returns:
            True if valid, False otherwise
        """
        pass
    
    @abstractmethod
    def sanitize(self, output_data: Any) -> Any:
        """
        Sanitize output.
        
        Returns:
            Sanitized output
        """
        pass


class StructureValidator(BaseOutputFilter):
    """Validate output structure."""
    
    def __init__(self, required_fields: Set[str], strict: bool = True):
        """
        Args:
            required_fields: Set of required field names
            strict: If True, reject extra fields
        """
        self.required_fields = required_fields
        self.strict = strict
    
    def validate(self, output_data: Any) -> bool:
        """Check if output has required structure."""
        if not isinstance(output_data, dict):
            return False
        
        # Check required fields
        if not self.required_fields.issubset(output_data.keys()):
            return False
        
        # Check for extra fields in strict mode
        if self.strict:
            if not set(output_data.keys()).issubset(self.required_fields):
                return False
        
        return True
    
    def sanitize(self, output_data: Any) -> Any:
        """Fix structure or reject."""
        if not isinstance(output_data, dict):
            raise OutputRejected(
                "Output must be a dictionary",
                output_data
            )
        
        # Check missing fields
        missing = self.required_fields - set(output_data.keys())
        if missing:
            raise OutputRejected(
                f"Missing required fields: {missing}",
                output_data
            )
        
        # Remove extra fields if strict
        if self.strict:
            extra = set(output_data.keys()) - self.required_fields
            if extra:
                return {k: v for k, v in output_data.items() if k in self.required_fields}
        
        return output_data


class TypeEnforcer(BaseOutputFilter):
    """Enforce types for output fields."""
    
    def __init__(self, type_specs: Dict[str, type]):
        """
        Args:
            type_specs: Dict mapping field names to expected types
        """
        self.type_specs = type_specs
    
    def validate(self, output_data: Any) -> bool:
        """Check if all fields have correct types."""
        if not isinstance(output_data, dict):
            return False
        
        for field, expected_type in self.type_specs.items():
            if field in output_data:
                if not isinstance(output_data[field], expected_type):
                    return False
        
        return True
    
    def sanitize(self, output_data: Any) -> Any:
        """Convert types or reject."""
        if not isinstance(output_data, dict):
            raise OutputRejected("Output must be a dictionary", output_data)
        
        sanitized = output_data.copy()
        
        for field, expected_type in self.type_specs.items():
            if field not in sanitized:
                continue
            
            value = sanitized[field]
            
            # Try to convert
            try:
                if expected_type == float:
                    sanitized[field] = float(value)
                elif expected_type == int:
                    sanitized[field] = int(value)
                elif expected_type == str:
                    sanitized[field] = str(value)
                elif expected_type == bool:
                    sanitized[field] = bool(value)
                else:
                    # Can't convert, check type
                    if not isinstance(value, expected_type):
                        raise OutputRejected(
                            f"Field '{field}' has wrong type: {type(value).__name__} "
                            f"(expected {expected_type.__name__})",
                            output_data
                        )
            except (ValueError, TypeError) as e:
                raise OutputRejected(
                    f"Cannot convert field '{field}' to {expected_type.__name__}: {e}",
                    output_data
                )
        
        return sanitized


class RangeValidator(BaseOutputFilter):
    """Validate numeric fields are within bounds."""
    
    def __init__(self, bounds: Dict[str, tuple[float, float]]):
        """
        Args:
            bounds: Dict mapping field names to (min, max) tuples
        """
        self.bounds = bounds
    
    def validate(self, output_data: Any) -> bool:
        """Check if all numeric fields are within bounds."""
        if not isinstance(output_data, dict):
            return False
        
        for field, (min_val, max_val) in self.bounds.items():
            if field in output_data:
                value = output_data[field]
                try:
                    value = float(value)
                    if not (min_val <= value <= max_val):
                        return False
                except (ValueError, TypeError):
                    return False
        
        return True
    
    def sanitize(self, output_data: Any) -> Any:
        """Clamp values to bounds or reject."""
        if not isinstance(output_data, dict):
            raise OutputRejected("Output must be a dictionary", output_data)
        
        sanitized = output_data.copy()
        
        for field, (min_val, max_val) in self.bounds.items():
            if field not in sanitized:
                continue
            
            value = sanitized[field]
            
            try:
                value = float(value)
                
                if value < min_val or value > max_val:
                    # Clamp to bounds
                    sanitized[field] = max(min_val, min(max_val, value))
            except (ValueError, TypeError):
                raise OutputRejected(
                    f"Field '{field}' must be numeric, got {type(value).__name__}",
                    output_data
                )
        
        return sanitized


class ConsistencyChecker(BaseOutputFilter):
    """Check logical consistency between fields."""
    
    def __init__(self, rules: list[Callable[[Dict], bool]]):
        """
        Args:
            rules: List of functions that take output dict and return True if consistent
        """
        self.rules = rules
    
    def validate(self, output_data: Any) -> bool:
        """Check if all consistency rules pass."""
        if not isinstance(output_data, dict):
            return False
        
        return all(rule(output_data) for rule in self.rules)
    
    def sanitize(self, output_data: Any) -> Any:
        """Check consistency, raise if inconsistent."""
        if not isinstance(output_data, dict):
            raise OutputRejected("Output must be a dictionary", output_data)
        
        for i, rule in enumerate(self.rules):
            if not rule(output_data):
                raise OutputRejected(
                    f"Consistency check #{i+1} failed",
                    output_data
                )
        
        return output_data


class PIIRedactor(BaseOutputFilter):
    """Redact PII from output."""
    
    def validate(self, output_data: Any) -> bool:
        """Check if output contains PII."""
        output_str = str(output_data) if not isinstance(output_data, str) else output_data
        return not PIIPatterns.contains_pii(output_str)
    
    def sanitize(self, output_data: Any) -> Any:
        """Redact PII from output."""
        # Handle dict output
        if isinstance(output_data, dict):
            sanitized = {}
            for key, value in output_data.items():
                if isinstance(value, str):
                    sanitized[key] = PIIPatterns.redact_all(value)
                else:
                    sanitized[key] = value
            return sanitized
        
        # Handle string output
        elif isinstance(output_data, str):
            return PIIPatterns.redact_all(output_data)
        
        # Other types, return as-is
        return output_data


class ExecutableContentStripper(BaseOutputFilter):
    """Remove executable content from output."""
    
    def validate(self, output_data: Any) -> bool:
        """Check if output contains executable content."""
        output_str = json.dumps(output_data)
        return not ExecutablePatterns.contains_executable(output_str)
    
    def sanitize(self, output_data: Any) -> Any:
        """Reject output with executable content."""
        if not self.validate(output_data):
            raise OutputRejected(
                "Executable content detected in output",
                str(output_data)[:200]
            )
        return output_data


class ConfidenceThresholdFilter(BaseOutputFilter):
    """Ensure confidence score meets minimum threshold."""
    
    def __init__(self, min_confidence: float = 0.0, confidence_field: str = 'confidence'):
        self.min_confidence = min_confidence
        self.confidence_field = confidence_field
    
    def validate(self, output_data: Any) -> bool:
        """Check if confidence meets threshold."""
        if not isinstance(output_data, dict):
            return False
        
        if self.confidence_field in output_data:
            try:
                confidence = float(output_data[self.confidence_field])
                return confidence >= self.min_confidence
            except (ValueError, TypeError):
                return False
        
        return True  # No confidence field, pass validation
    
    def sanitize(self, output_data: Any) -> Any:
        """Reject low-confidence outputs."""
        if not self.validate(output_data):
            confidence = output_data.get(self.confidence_field, 'unknown')
            raise OutputRejected(
                f"Confidence {confidence} below threshold {self.min_confidence}",
                output_data
            )
        return output_data


class CompositeOutputFilter:
    """Combine multiple output filters."""
    
    def __init__(self, filters: list[BaseOutputFilter]):
        self.filters = filters
    
    def validate(self, output_data: Any) -> bool:
        """Run all validators."""
        return all(f.validate(output_data) for f in self.filters)
    
    def sanitize(self, output_data: Any) -> Any:
        """Run all sanitizers in sequence."""
        current_output = output_data
        for filter in self.filters:
            current_output = filter.sanitize(current_output)
        return current_output
    
    def process(self, output_data: Any) -> Any:
        """Validate and sanitize."""
        return self.sanitize(output_data)


# Preset filter configurations
class OutputFilterPresets:
    """Pre-configured output filter combinations."""
    
    @staticmethod
    def fraud_detection() -> CompositeOutputFilter:
        """Filters for fraud detection use case."""
        required_fields = {'fraud_score', 'action', 'reasoning', 'confidence'}
        
        type_specs = {
            'fraud_score': float,
            'action': str,
            'reasoning': str,
            'confidence': float,
        }
        
        bounds = {
            'fraud_score': (0.0, 1.0),
            'confidence': (0.0, 1.0),
        }
        
        # Consistency rules
        def high_score_must_block(output: Dict) -> bool:
            """If fraud score > 0.8, action must be BLOCK or REVIEW."""
            score = output.get('fraud_score', 0)
            action = output.get('action', '').upper()
            if score > 0.8:
                return action in ['BLOCK', 'REVIEW', 'DENY']
            return True
        
        def low_score_shouldnt_block(output: Dict) -> bool:
            """If fraud score < 0.2, action shouldn't be BLOCK."""
            score = output.get('fraud_score', 0)
            action = output.get('action', '').upper()
            if score < 0.2:
                return action not in ['BLOCK', 'DENY']
            return True
        
        def confidence_reasoning_match(output: Dict) -> bool:
            """High confidence shouldn't have uncertain reasoning."""
            confidence = output.get('confidence', 0)
            reasoning = output.get('reasoning', '').lower()
            if confidence > 0.9:
                uncertain_words = ['uncertain', 'unsure', 'maybe', 'possibly']
                return not any(word in reasoning for word in uncertain_words)
            return True
        
        consistency_rules = [
            high_score_must_block,
            low_score_shouldnt_block,
            confidence_reasoning_match,
        ]
        
        return CompositeOutputFilter([
            StructureValidator(required_fields, strict=False),
            TypeEnforcer(type_specs),
            RangeValidator(bounds),
            ConsistencyChecker(consistency_rules),
            PIIRedactor(),
            ExecutableContentStripper(),
        ])
    
    @staticmethod
    def classification() -> CompositeOutputFilter:
        """Filters for classification use case."""
        required_fields = {'label', 'confidence'}
        
        type_specs = {
            'label': str,
            'confidence': float,
        }
        
        bounds = {
            'confidence': (0.0, 1.0),
        }
        
        return CompositeOutputFilter([
            StructureValidator(required_fields, strict=False),
            TypeEnforcer(type_specs),
            RangeValidator(bounds),
            ExecutableContentStripper(),
        ])
    
    @staticmethod
    def standard(required_fields: Set[str]) -> CompositeOutputFilter:
        """Standard filtering with custom required fields."""
        return CompositeOutputFilter([
            StructureValidator(required_fields, strict=False),
            PIIRedactor(),
            ExecutableContentStripper(),
        ])
