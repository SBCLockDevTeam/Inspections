"""User-selected progress, independent of intake and export readiness."""
from typing import Literal

InspectionStatus = Literal["Open", "Closed", "Ready", "In Progress", "Return Visit Needed"]
