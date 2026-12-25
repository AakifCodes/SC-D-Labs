"""Module defining data classes for patients, doctors,

resources, and allocations.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Patient:
    """Represents a patient requiring medical care and resource allocation."""

    patient_id: str
    name: str
    urgency: str
    specialty: str
    resource_type: str
    priority_score: int
    waiting_time_hours: int


@dataclass
class Doctor:
    """Represents a doctor available in the hospital system."""

    doctor_id: str
    name: str
    specialty: str
    available: bool
    current_workload: int


@dataclass
class Resource:
    """Represents a hospital resource (e.g., equipment or room)."""

    resource_id: str
    name: str
    resource_type: str
    location: str
    available: bool


@dataclass
class Allocation:
    """Represents the final resource allocation result for a patient."""

    patient_id: str
    doctor_id: Optional[str]
    resource_id: Optional[str]
    algorithm: str
    cost: float
    status: str
