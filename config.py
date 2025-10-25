"""
Configuration module for Operating Theatre Digital Twin Simulation
"""
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from enum import Enum


class SessionType(Enum):
    """Operating session types"""
    AM = "AM"
    PM = "PM"
    ALL_DAY = "ALL_DAY"


class PatientPathway(Enum):
    """Patient care pathways"""
    WARD_TO_WARD = "Ward → Pre-op → OR → Recovery → Ward"
    DAY_SURGERY = "Day Surgery → Pre-op → OR → Recovery → Discharge"
    TO_ICU = "Ward → Pre-op → OR → ICU"


class Specialty(Enum):
    """Surgical specialties"""
    CARDIAC = "cardiac"
    THORACIC = "thoracic"
    GENERAL = "general"
    VASCULAR = "vascular"
    CARDIOLOGY = "cardiology"
    BRONCHOSCOPY = "bronchoscopy"
    UROLOGY = "urology"
    ORTHOPAEDICS = "orthopaedics"
    GASTROENTEROLOGY = "gastroenterology"


@dataclass
class SessionConfig:
    """Configuration for operating sessions"""
    AM_START: int = 8 * 60  # 08:00 in minutes
    AM_END: int = 13 * 60   # 13:00 in minutes
    PM_START: int = 13 * 60  # 13:00 in minutes
    PM_END: int = 18 * 60    # 18:00 in minutes
    ALL_DAY_START: int = 8 * 60  # 08:00 in minutes
    ALL_DAY_END: int = 18 * 60   # 18:00 in minutes
    FIRST_PATIENT_ADVANCE_TIME: int = 30  # Minutes before session start


@dataclass
class StaffConfig:
    """Configuration for staffing levels"""
    # Total available staff pool
    num_anaesthetists: int = 15
    num_surgeons: Dict[Specialty, int] = field(default_factory=lambda: {
        Specialty.CARDIAC: 2,
        Specialty.THORACIC: 2,
        Specialty.GENERAL: 3,
        Specialty.VASCULAR: 2,
        Specialty.CARDIOLOGY: 2,
        Specialty.BRONCHOSCOPY: 1,
        Specialty.UROLOGY: 2,
        Specialty.ORTHOPAEDICS: 3,
        Specialty.GASTROENTEROLOGY: 1,
    })
    num_preop_nurses: int = 8
    num_or_nurses: int = 24  # 2 per OR
    num_recovery_nurses: int = 12

    # Anaesthetist specialty coverage (specialties they DON'T cover)
    anaesthetist_exclusions: Dict[str, List[Specialty]] = field(default_factory=lambda: {})


@dataclass
class FacilityConfig:
    """Configuration for physical facilities"""
    num_operating_rooms: int = 12
    num_preop_bays: int = 6
    num_recovery_bays: int = 10
    num_icu_beds: int = 30


@dataclass
class TimingConfig:
    """Configuration for timing parameters"""
    # Pre-op timing (minutes)
    preop_mean: float = 30.0
    preop_std: float = 10.0

    # Recovery timing (minutes)
    recovery_mean: float = 60.0
    recovery_std: float = 20.0

    # When to send for next patient (minutes before expected end)
    send_for_trigger: str = "surgeon_closing"  # Alternative: could be X minutes before end

    # Procedure times are specialty and procedure-specific (handled in data_generator)


@dataclass
class SimulationConfig:
    """Master configuration for the simulation"""
    # Simulation duration
    sim_duration_days: int = 1
    warmup_duration_days: float = 0  # No warmup for now

    # Random seed for reproducibility
    random_seed: int = 42

    # Component configurations
    session: SessionConfig = field(default_factory=SessionConfig)
    staff: StaffConfig = field(default_factory=StaffConfig)
    facility: FacilityConfig = field(default_factory=FacilityConfig)
    timing: TimingConfig = field(default_factory=TimingConfig)

    # Operating room specialty assignments (OR_id -> Specialty)
    or_assignments: Dict[int, Specialty] = field(default_factory=lambda: {
        0: Specialty.CARDIAC,
        1: Specialty.CARDIAC,
        2: Specialty.THORACIC,
        3: Specialty.GENERAL,
        4: Specialty.GENERAL,
        5: Specialty.VASCULAR,
        6: Specialty.CARDIOLOGY,
        7: Specialty.BRONCHOSCOPY,
        8: Specialty.UROLOGY,
        9: Specialty.ORTHOPAEDICS,
        10: Specialty.ORTHOPAEDICS,
        11: Specialty.GASTROENTEROLOGY,
    })

    # Daily OR sessions (OR_id -> SessionType)
    or_sessions: Dict[int, SessionType] = field(default_factory=lambda: {
        0: SessionType.ALL_DAY,
        1: SessionType.AM,
        2: SessionType.ALL_DAY,
        3: SessionType.ALL_DAY,
        4: SessionType.PM,
        5: SessionType.ALL_DAY,
        6: SessionType.AM,
        7: SessionType.PM,
        8: SessionType.ALL_DAY,
        9: SessionType.ALL_DAY,
        10: SessionType.AM,
        11: SessionType.PM,
    })

    def get_session_times(self, session_type: SessionType) -> Tuple[int, int]:
        """Get start and end times for a session type"""
        if session_type == SessionType.AM:
            return (self.session.AM_START, self.session.AM_END)
        elif session_type == SessionType.PM:
            return (self.session.PM_START, self.session.PM_END)
        else:  # ALL_DAY
            return (self.session.ALL_DAY_START, self.session.ALL_DAY_END)
