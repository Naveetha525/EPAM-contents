#!/usr/bin/env python
import sys
sys.path.insert(0, '.')

from src.guardrails import detect_pii, get_security_warning

# Test 1: Password detection
test_msg = "my password is 2345"
has_pii, sanitized = detect_pii(test_msg)
print(f"Test 1 - Input: {test_msg}")
print(f"Has PII: {has_pii}")
print(f"Sanitized: {sanitized}")
print(f"Warning: {get_security_warning(test_msg)}\n")

# Test 2: Credit card detection
test_msg2 = "my card is 1234-5678-9012-3456"
has_pii2, sanitized2 = detect_pii(test_msg2)
print(f"Test 2 - Input: {test_msg2}")
print(f"Has PII: {has_pii2}")
print(f"Sanitized: {sanitized2}")
print(f"Warning: {get_security_warning(test_msg2)}\n")

# Test 3: Normal message
test_msg3 = "I want to reserve a parking space"
has_pii3, sanitized3 = detect_pii(test_msg3)
print(f"Test 3 - Input: {test_msg3}")
print(f"Has PII: {has_pii3}")
print(f"Sanitized: {sanitized3}")
print(f"Warning: {get_security_warning(test_msg3)}")
