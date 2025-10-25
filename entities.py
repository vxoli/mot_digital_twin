"""
Entity classes for the Operating Theatre Digital Twin Simulation
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from config import PatientPathway, Specialty
import uuid


@dataclass
class Patient:
    """Patient entity"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    specialty: Specialty = Specialty.GENERAL
    pathway: PatientPathway = PatientPathway.WARD_TO_WARD
    procedure_name: str = "Unknown"

    # Scheduled times
    scheduled_or: int = 0  # OR number
    scheduled_start_time: float = 0.0  # Minutes from simulation start
    expected_procedure_duration: float = 0.0  # Minutes

    # Actual times (populated during simulation)
    sent_for_time: Optional[float] = None
    preop_arrival_time: Optional[float] = None
    preop_start_time: Optional[float] = None
    preop_end_time: Optional[float] = None
    or_entry_time: Optional[float] = None
    surgery_start_time: Optional[float] = None
    surgery_end_time: Optional[float] = None
    or_exit_time: Optional[float] = None
    recovery_entry_time: Optional[float] = None
    recovery_exit_time: Optional[float] = None
    icu_entry_time: Optional[float] = None
    discharge_time: Optional[float] = None

    # Actual durations (populated during simulation)
    actual_preop_duration: Optional[float] = None
    actual_procedure_duration: Optional[float] = None
    actual_recovery_duration: Optional[float] = None

    def get_wait_times(self) -> Dict[str, Optional[float]]:
        """Calculate waiting times at different stages"""
        waits = {}

        # Wait for preop (from sent for to preop start)
        if self.sent_for_time is not None and self.preop_start_time is not None:
            waits['preop_wait'] = self.preop_start_time - self.sent_for_time
        else:
            waits['preop_wait'] = None

        # Wait for OR (from preop end to OR entry)
        if self.preop_end_time is not None and self.or_entry_time is not None:
            waits['or_wait'] = self.or_entry_time - self.preop_end_time
        else:
            waits['or_wait'] = None

        # Wait for recovery (from OR exit to recovery entry)
        if self.or_exit_time is not None and self.recovery_entry_time is not None:
            waits['recovery_wait'] = self.recovery_entry_time - self.or_exit_time
        else:
            waits['recovery_wait'] = None

        return waits

    def get_total_time(self) -> Optional[float]:
        """Calculate total time in system"""
        if self.sent_for_time is not None:
            end_time = self.discharge_time or self.icu_entry_time
            if end_time is not None:
                return end_time - self.sent_for_time
        return None


@dataclass
class Surgeon:
    """Surgeon entity"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = "Surgeon"
    specialty: Specialty = Specialty.GENERAL
    assigned_or: Optional[int] = None  # OR number assigned for the day

    def __repr__(self):
        return f"Surgeon({self.name}, {self.specialty.value}, OR:{self.assigned_or})"


@dataclass
class Anaesthetist:
    """Anaesthetist entity"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = "Anaesthetist"
    excluded_specialties: list = field(default_factory=list)  # Specialties they don't cover
    assigned_or: Optional[int] = None  # OR number assigned for the day

    def can_cover(self, specialty: Specialty) -> bool:
        """Check if anaesthetist can cover this specialty"""
        return specialty not in self.excluded_specialties

    def __repr__(self):
        return f"Anaesthetist({self.name}, OR:{self.assigned_or})"


@dataclass
class Nurse:
    """Nurse entity"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = "Nurse"
    role: str = "OR"  # "PreOp", "OR", "Recovery"
    assigned_location: Optional[int] = None  # OR/bay number assigned

    def __repr__(self):
        return f"Nurse({self.name}, {self.role}, Location:{self.assigned_location})"


@dataclass
class ScheduledCase:
    """A scheduled surgical case"""
    patient: Patient
    or_number: int
    position_in_list: int  # 1st case, 2nd case, etc.
    session_type: str  # AM, PM, ALL_DAY

    def __repr__(self):
        return f"Case(OR{self.or_number}, Pos:{self.position_in_list}, {self.patient.specialty.value})"
