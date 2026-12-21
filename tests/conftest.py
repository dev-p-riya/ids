"""Make backend/ importable (the API uses flat imports like
`from routes.predict import router`, run from inside backend/)."""

import os
import sys

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "backend"),
)
