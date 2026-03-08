"""
Custom exceptions for SLM Guardian.
"""


class SLMGuardianException(Exception):
    """Base exception for all SLM Guardian errors."""
    pass


class SecurityViolation(SLMGuardianException):
    """Raised when input or output fails security checks."""
    pass


class ValidationError(SLMGuardianException):
    """Raised when validation fails."""
    pass


class InputRejected(SecurityViolation):
    """Raised when input is rejected by filters."""
    def __init__(self, reason: str, original_input: str = None):
        self.reason = reason
        self.original_input = original_input
        super().__init__(f"Input rejected: {reason}")


class OutputRejected(SecurityViolation):
    """Raised when output is rejected by filters."""
    def __init__(self, reason: str, original_output: dict = None):
        self.reason = reason
        self.original_output = original_output
        super().__init__(f"Output rejected: {reason}")


class ModelError(SLMGuardianException):
    """Raised when the underlying model fails."""
    pass


class ConfigurationError(SLMGuardianException):
    """Raised when configuration is invalid."""
    pass


class TimeoutError(SLMGuardianException):
    """Raised when operation exceeds timeout."""
    pass
