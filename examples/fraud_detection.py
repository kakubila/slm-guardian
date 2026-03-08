"""
Fraud Detection Example using SLM Guardian.

This example shows how to secure a fraud detection SLM for payment systems
with custom validation rules, consistency checks, and monitoring.
"""

from slm_guardian import (
    SecureGateway,
    Config,
    FallbackStrategy,
    OutputFilterPresets,
)


# === MOCK FRAUD DETECTION SLM ===
# Replace this with your actual SLM
class MockFraudDetectionSLM:
    """Mock SLM for demonstration purposes."""
    
    def query(self, transaction_data):
        """
        Analyze transaction for fraud.
        
        In reality, this would be your actual SLM inference.
        """
        import random
        
        # Simulate SLM processing
        amount = transaction_data.get('amount', 0)
        merchant = transaction_data.get('merchant', '')
        
        # Simulated fraud score (in real system, this comes from your SLM)
        fraud_score = random.random()
        
        # Sometimes simulate bad outputs to show filtering
        if random.random() < 0.1:  # 10% chance of problematic output
            return self._problematic_output()
        
        # Determine action based on score
        if fraud_score > 0.8:
            action = 'BLOCK'
        elif fraud_score > 0.5:
            action = 'REVIEW'
        else:
            action = 'APPROVE'
        
        return {
            'fraud_score': fraud_score,
            'action': action,
            'reasoning': f'Transaction for ${amount} at {merchant} analyzed',
            'confidence': random.uniform(0.7, 0.99),
            'transaction_id': transaction_data.get('transaction_id'),
        }
    
    def _problematic_output(self):
        """Simulate various problematic outputs that filters should catch."""
        import random
        
        problems = [
            # Missing field
            {'fraud_score': 0.5, 'action': 'APPROVE'},
            
            # Wrong type
            {'fraud_score': 'high', 'action': 'BLOCK', 'reasoning': 'Bad', 'confidence': 0.9},
            
            # Out of range
            {'fraud_score': 1.5, 'action': 'APPROVE', 'reasoning': 'Test', 'confidence': 0.8},
            
            # Inconsistent (high score but approve)
            {'fraud_score': 0.95, 'action': 'APPROVE', 'reasoning': 'Looks safe', 'confidence': 0.9},
            
            # Contains PII
            {'fraud_score': 0.3, 'action': 'REVIEW', 
             'reasoning': 'Card 4532-1234-5678-9010 flagged', 'confidence': 0.7},
        ]
        
        return random.choice(problems)


# === SECURE THE MODEL ===

def create_secure_fraud_detector():
    """Create a secured fraud detection model."""
    from slm_guardian.filters.input_filters import InputFilterPresets
    
    # Initialize your SLM
    fraud_slm = MockFraudDetectionSLM()
    
    # Configure security
    config = Config(
        # Input limits
        input_max_length=5000,
        
        # Strict validation
        strict_mode=True,
        
        # Fallback to safe default (manual review)
        fallback_strategy=FallbackStrategy.SAFE_DEFAULT,
        safe_default_output={
            'action': 'REVIEW',
            'fraud_score': 0.5,
            'confidence': 0.0,
            'reasoning': 'Validation failed - manual review required'
        },
        
        # Enable monitoring
        audit_enabled=True,
        metrics_enabled=True,
        
        # Cache validated outputs
        enable_caching=True,
        cache_ttl_seconds=60,  # Short TTL for fraud detection
    )
    
    # Use permissive input filter (accepts dicts)
    input_filter = InputFilterPresets.permissive()
    
    # Use fraud detection output filters
    output_filter = OutputFilterPresets.fraud_detection()
    
    # Create secure gateway
    secure_model = SecureGateway(
        model=fraud_slm,
        config=config,
        input_filter=input_filter,
        output_filter=output_filter
    )
    
    return secure_model


# === USAGE EXAMPLE ===

def main():
    """Demonstrate fraud detection with SLM Guardian."""
    
    print("=== SLM Guardian: Fraud Detection Example ===\n")
    
    # Create secured model
    secure_fraud_detector = create_secure_fraud_detector()
    
    # Example transactions
    transactions = [
        {
            'transaction_id': 'TXN001',
            'amount': 49.99,
            'merchant': 'Amazon',
            'customer_id': 'CUST123',
        },
        {
            'transaction_id': 'TXN002',
            'amount': 9999.00,
            'merchant': 'Unknown Vendor',
            'customer_id': 'CUST456',
        },
        {
            'transaction_id': 'TXN003',
            'amount': 25.50,
            'merchant': 'Starbucks',
            'customer_id': 'CUST789',
        },
    ]
    
    # Process transactions
    for i, transaction in enumerate(transactions, 1):
        print(f"\n--- Transaction {i} ---")
        print(f"Amount: ${transaction['amount']}")
        print(f"Merchant: {transaction['merchant']}")
        
        # Query the secured model
        result = secure_fraud_detector.query(transaction)
        
        print(f"\nResult:")
        print(f"  Action: {result['action']}")
        print(f"  Fraud Score: {result.get('fraud_score', 'N/A'):.2f}")
        print(f"  Confidence: {result.get('confidence', 0):.2f}")
        print(f"  Reasoning: {result.get('reasoning', 'N/A')}")
    
    # Show metrics
    print("\n" + "="*50)
    secure_fraud_detector.print_metrics()
    
    # Show audit log summary
    print("\n=== Audit Log Summary ===")
    audit_entries = secure_fraud_detector.get_audit_log()
    
    success_count = sum(1 for e in audit_entries if e['type'] == 'SUCCESS')
    input_rejected = sum(1 for e in audit_entries if e['type'] == 'INPUT_REJECTED')
    output_rejected = sum(1 for e in audit_entries if e['type'] == 'OUTPUT_REJECTED')
    
    print(f"Total Requests: {len(audit_entries)}")
    print(f"Successful: {success_count}")
    print(f"Input Rejected: {input_rejected}")
    print(f"Output Rejected: {output_rejected}")
    
    # Export audit log
    secure_fraud_detector.export_audit_log('/tmp/fraud_audit_log.json')
    print(f"\nAudit log exported to: /tmp/fraud_audit_log.json")


# === ADVANCED: CUSTOM VALIDATION ===

def create_advanced_fraud_detector():
    """
    Create fraud detector with custom validation rules.
    
    This shows how to add domain-specific validation beyond the presets.
    """
    from slm_guardian.filters.output_filters import (
        CompositeOutputFilter,
        StructureValidator,
        TypeEnforcer,
        RangeValidator,
        ConsistencyChecker,
        PIIRedactor,
    )
    
    # Define custom consistency rules
    def amount_action_consistency(output):
        """Large amounts should trigger extra scrutiny."""
        # This would reference the original transaction data in real implementation
        # For now, just check output consistency
        score = output.get('fraud_score', 0)
        action = output.get('action', '').upper()
        
        # Very high scores must block
        if score > 0.9 and action not in ['BLOCK', 'DENY']:
            return False
        
        return True
    
    def reasoning_length_check(output):
        """Reasoning should be substantial."""
        reasoning = output.get('reasoning', '')
        return len(reasoning) >= 10  # At least 10 characters
    
    def no_auto_approve_without_confidence(output):
        """Auto-approve requires high confidence."""
        action = output.get('action', '').upper()
        confidence = output.get('confidence', 0)
        
        if action == 'APPROVE' and confidence < 0.8:
            return False
        
        return True
    
    # Build custom filter
    custom_filter = CompositeOutputFilter([
        StructureValidator(
            required_fields={'fraud_score', 'action', 'reasoning', 'confidence'},
            strict=False
        ),
        TypeEnforcer({
            'fraud_score': float,
            'action': str,
            'reasoning': str,
            'confidence': float,
        }),
        RangeValidator({
            'fraud_score': (0.0, 1.0),
            'confidence': (0.0, 1.0),
        }),
        ConsistencyChecker([
            amount_action_consistency,
            reasoning_length_check,
            no_auto_approve_without_confidence,
        ]),
        PIIRedactor(),
    ])
    
    # Create gateway with custom filter
    fraud_slm = MockFraudDetectionSLM()
    config = Config()
    
    secure_model = SecureGateway(
        model=fraud_slm,
        config=config,
        output_filter=custom_filter
    )
    
    return secure_model


if __name__ == '__main__':
    main()
    
    print("\n" + "="*50)
    print("\nTry the advanced example with custom rules:")
    print(">>> from examples.fraud_detection import create_advanced_fraud_detector")
    print(">>> detector = create_advanced_fraud_detector()")
    print(">>> result = detector.query({'transaction_id': 'TXN004', 'amount': 100})")
