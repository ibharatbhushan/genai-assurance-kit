"""GenAI Assurance Kit: risk-tier, test and document GenAI use cases in regulated finance."""

__version__ = "0.1.0"

from .providers import get_provider  # noqa: E402
from .runner import load_suite, run_suite  # noqa: E402
from .tiering import assess  # noqa: E402
from .report import validation_report  # noqa: E402

__all__ = ["get_provider", "load_suite", "run_suite", "assess", "validation_report", "__version__"]
