import sys
from pathlib import Path

# Make `labs.shared.mock_api` importable when pytest runs from any directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
