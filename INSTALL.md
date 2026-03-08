# Quick Installation Guide

## Install the Library

```bash
# Navigate to the directory
cd slm-guardian

# Install in editable mode (recommended for development)
pip install -e .

# Or install normally
pip install .
```

## Verify Installation

```bash
# Run the fraud detection example
PYTHONPATH=src python examples/fraud_detection.py
```

You should see output like:
```
=== SLM Guardian: Fraud Detection Example ===

--- Transaction 1 ---
Amount: $49.99
Merchant: Amazon

Result:
  Action: APPROVE
  Fraud Score: 0.13
  Confidence: 0.81
  ...
```

## Run Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=slm_guardian --cov-report=html
```

## Use in Your Project

```python
from slm_guardian import secure_model

# Wrap your SLM
secure_slm = secure_model(your_model, preset='balanced')

# Use it
result = secure_slm.query(user_input)
```

## For Payment/Fraud Detection

```python
from slm_guardian import SecureGateway, Config, OutputFilterPresets

config = Config(
    strict_mode=True,
    fallback_strategy='safe_default',
)

gateway = SecureGateway(
    model=your_fraud_slm,
    config=config,
    output_filter=OutputFilterPresets.fraud_detection()
)

result = gateway.query(transaction_data)
```

## Troubleshooting

### Import Error
If you get `ModuleNotFoundError: No module named 'slm_guardian'`:
```bash
# Make sure you installed it
pip install -e .

# Or add to PYTHONPATH
export PYTHONPATH=/path/to/slm-guardian/src:$PYTHONPATH
```

### Test Failures
If tests fail:
```bash
# Install test dependencies
pip install -r requirements.txt

# Run tests with verbose output
pytest tests/ -vv
```

## Next Steps

1. Review `examples/fraud_detection.py` for a complete example
2. Read `docs/quickstart.md` for detailed usage
3. Check `README.md` for full documentation
4. Customize filters for your domain

---

**You're all set!** 🚀
