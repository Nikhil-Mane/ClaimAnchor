"""ClaimAnchor: a deterministic grounded-or-not checker."""

__version__ = "1.0.0"

from .checker import check
from .models import Verdict

__all__ = ["check", "Verdict", "__version__"]
