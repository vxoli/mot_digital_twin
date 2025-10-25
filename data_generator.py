"""
Synthetic data generator for procedure times and schedules
"""
import numpy as np
from typing import Dict, Tuple, List
from config import Specialty, SessionType, PatientPathway


class ProcedureDataGenerator:
    """Generates synthetic procedure data based on specialty"""

    def __init__(self, random_seed: int = 42):
        self.rng = np.random.RandomState(random_seed)

        # Procedure time parameters by specialty (mean, std in minutes)
        # These are LogNormal parameters (mu, sigma)
        self.procedure_times = {
            Specialty.CARDIAC: {
                'CABG': (np.log(240), 0.3),  # ~4 hours, moderate variation
                'Valve Replacement': (np.log(210), 0.25),
                'ASD Repair': (np.log(180), 0.3),
            },
            Specialty.THORACIC: {
                'Lobectomy': (np.log(180), 0.35),
                'Wedge Resection': (np.log(120), 0.3),
                'Mediastinoscopy': (np.log(60), 0.25),
            },
            Specialty.GENERAL: {
                'Cholecystectomy': (np.log(75), 0.3),
                'Hernia Repair': (np.log(90), 0.35),
                'Appendectomy': (np.log(60), 0.4),
                'Bowel Resection': (np.log(150), 0.3),
            },
            Specialty.VASCULAR: {
                'AAA Repair': (np.log(210), 0.3),
                'Carotid Endarterectomy': (np.log(120), 0.25),
                'Fem-Pop Bypass': (np.log(180), 0.3),
            },
            Specialty.CARDIOLOGY: {
                'Angiogram': (np.log(45), 0.35),
                'PCI': (np.log(90), 0.4),
                'Pacemaker': (np.log(60), 0.3),
            },
            Specialty.BRONCHOSCOPY: {
                'Diagnostic Bronchoscopy': (np.log(30), 0.3),
                'EBUS': (np.log(60), 0.35),
                'Therapeutic Bronchoscopy': (np.log(45), 0.4),
            },
            Specialty.UROLOGY: {
                'TURP': (np.log(75), 0.3),
                'Nephrectomy': (np.log(150), 0.35),
                'Cystoscopy': (np.log(30), 0.35),
                'Prostatectomy': (np.log(180), 0.3),
            },
            Specialty.ORTHOPAEDICS: {
                'Total Hip Replacement': (np.log(120), 0.25),
                'Total Knee Replacement': (np.log(105), 0.25),
                'ACL Repair': (np.log(90), 0.3),
                'Shoulder Arthroscopy': (np.log(75), 0.35),
            },
            Specialty.GASTROENTEROLOGY: {
                'Colonoscopy': (np.log(30), 0.35),
                'ERCP': (np.log(60), 0.4),
                'EGD': (np.log(25), 0.3),
            },
        }

        # Pathway probabilities by specialty
        self.pathway_probabilities = {
            Specialty.CARDIAC: {
                PatientPathway.WARD_TO_WARD: 0.3,
                PatientPathway.DAY_SURGERY: 0.0,
                PatientPathway.TO_ICU: 0.7,
            },
            Specialty.THORACIC: {
                PatientPathway.WARD_TO_WARD: 0.5,
                PatientPathway.DAY_SURGERY: 0.1,
                PatientPathway.TO_ICU: 0.4,
            },
            Specialty.GENERAL: {
                PatientPathway.WARD_TO_WARD: 0.4,
                PatientPathway.DAY_SURGERY: 0.5,
                PatientPathway.TO_ICU: 0.1,
            },
            Specialty.VASCULAR: {
                PatientPathway.WARD_TO_WARD: 0.6,
                PatientPathway.DAY_SURGERY: 0.2,
                PatientPathway.TO_ICU: 0.2,
            },
            Specialty.CARDIOLOGY: {
                PatientPathway.WARD_TO_WARD: 0.3,
                PatientPathway.DAY_SURGERY: 0.6,
                PatientPathway.TO_ICU: 0.1,
            },
            Specialty.BRONCHOSCOPY: {
                PatientPathway.WARD_TO_WARD: 0.2,
                PatientPathway.DAY_SURGERY: 0.8,
                PatientPathway.TO_ICU: 0.0,
            },
            Specialty.UROLOGY: {
                PatientPathway.WARD_TO_WARD: 0.3,
                PatientPathway.DAY_SURGERY: 0.6,
                PatientPathway.TO_ICU: 0.1,
            },
            Specialty.ORTHOPAEDICS: {
                PatientPathway.WARD_TO_WARD: 0.5,
                PatientPathway.DAY_SURGERY: 0.4,
                PatientPathway.TO_ICU: 0.1,
            },
            Specialty.GASTROENTEROLOGY: {
                PatientPathway.WARD_TO_WARD: 0.1,
                PatientPathway.DAY_SURGERY: 0.9,
                PatientPathway.TO_ICU: 0.0,
            },
        }

    def get_procedure_duration(self, specialty: Specialty, procedure_name: str = None) -> float:
        """
        Generate a procedure duration using LogNormal distribution

        Args:
            specialty: The surgical specialty
            procedure_name: Specific procedure (if None, random procedure chosen)

        Returns:
            Duration in minutes
        """
        if specialty not in self.procedure_times:
            # Default for unknown specialty
            mu, sigma = np.log(90), 0.35
        else:
            procedures = self.procedure_times[specialty]
            if procedure_name and procedure_name in procedures:
                mu, sigma = procedures[procedure_name]
            else:
                # Pick random procedure for this specialty
                mu, sigma = self.rng.choice(list(procedures.values()))

        # Sample from lognormal distribution
        duration = self.rng.lognormal(mu, sigma)
        return max(10, duration)  # Minimum 10 minutes

    def get_random_procedure_name(self, specialty: Specialty) -> str:
        """Get a random procedure name for a specialty"""
        if specialty in self.procedure_times:
            return self.rng.choice(list(self.procedure_times[specialty].keys()))
        return "Unknown Procedure"

    def get_pathway(self, specialty: Specialty) -> PatientPathway:
        """Randomly select a patient pathway based on specialty"""
        if specialty not in self.pathway_probabilities:
            return PatientPathway.WARD_TO_WARD

        pathways = list(self.pathway_probabilities[specialty].keys())
        probabilities = list(self.pathway_probabilities[specialty].values())

        return self.rng.choice(pathways, p=probabilities)

    def get_preop_duration(self, mean: float = 30.0, std: float = 10.0) -> float:
        """Generate pre-op duration using LogNormal distribution"""
        mu = np.log(mean) - 0.5 * np.log(1 + (std / mean) ** 2)
        sigma = np.sqrt(np.log(1 + (std / mean) ** 2))
        duration = self.rng.lognormal(mu, sigma)
        return max(5, duration)  # Minimum 5 minutes

    def get_recovery_duration(self, mean: float = 60.0, std: float = 20.0) -> float:
        """Generate recovery duration using LogNormal distribution"""
        mu = np.log(mean) - 0.5 * np.log(1 + (std / mean) ** 2)
        sigma = np.sqrt(np.log(1 + (std / mean) ** 2))
        duration = self.rng.lognormal(mu, sigma)
        return max(15, duration)  # Minimum 15 minutes

    def generate_case_list_for_or(
        self,
        or_number: int,
        specialty: Specialty,
        session_type: SessionType,
        session_start: int,
        session_end: int
    ) -> List[Tuple[str, float, PatientPathway]]:
        """
        Generate a case list for an OR session

        Args:
            or_number: OR identifier
            specialty: Specialty for this OR
            session_type: AM, PM, or ALL_DAY
            session_start: Session start time in minutes
            session_end: Session end time in minutes

        Returns:
            List of (procedure_name, expected_duration, pathway) tuples
        """
        cases = []
        total_time = 0
        session_duration = session_end - session_start

        # Add cases until we fill the session (with some buffer)
        while total_time < session_duration * 0.85:  # Don't overschedule
            procedure_name = self.get_random_procedure_name(specialty)
            duration = self.get_procedure_duration(specialty, procedure_name)
            pathway = self.get_pathway(specialty)

            if total_time + duration <= session_duration * 1.1:  # Allow some overrun
                cases.append((procedure_name, duration, pathway))
                total_time += duration
            else:
                # Try to fit a shorter case
                if len(cases) == 0 or session_duration - total_time > 30:
                    # Force a shorter procedure
                    procedure_name = self.get_random_procedure_name(specialty)
                    duration = min(duration, session_duration - total_time)
                    pathway = self.get_pathway(specialty)
                    cases.append((procedure_name, duration, pathway))
                break

        return cases
