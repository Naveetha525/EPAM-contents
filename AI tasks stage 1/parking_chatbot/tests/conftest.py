# conftest.py - pytest configuration
import sys
from pathlib import Path

# Add project root (parent of tests/) to Python path so `src` imports work
sys.path.insert(0, str(Path(__file__).parent.parent))
