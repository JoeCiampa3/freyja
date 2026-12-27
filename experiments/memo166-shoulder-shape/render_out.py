"""Where render.py leaves its rows."""
import tempfile
from pathlib import Path

OUT = Path(tempfile.gettempdir()) / "memo166"
