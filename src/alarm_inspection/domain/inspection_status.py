"""User-selected progress, independent of intake and export readiness."""
from typing import Literal

InspectionStatus = Literal["Closed", "Ready", "In Progress", "Return Visit Needed", "Impeded"]

InspectionReason = Literal[
    "Return with Paperwork", "Parts/Repairs Needed", "Unable to Find Point(s)",
    "Point Not Accessible", "Sr. Tech Needed", "Missing Signals",
]
