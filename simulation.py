"""
Main Discrete Event Simulation Engine for Operating Theatre Digital Twin
Uses SimPy for discrete event simulation
"""
import simpy
from typing import List, Dict, Optional
import numpy as np
from collections import defaultdict

from config import SimulationConfig, Specialty, SessionType, PatientPathway
from entities import Patient, Surgeon, Anaesthetist, Nurse, ScheduledCase
from data_generator import ProcedureDataGenerator


class OperatingTheatreSimulation:
    """Main simulation class for the operating theatre complex"""

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.env = simpy.Environment()
        self.data_generator = ProcedureDataGenerator(config.random_seed)
        self.rng = np.random.RandomState(config.random_seed)

        # Resources
        self.preop_bays = simpy.Resource(self.env, capacity=config.facility.num_preop_bays)
        self.recovery_bays = simpy.Resource(self.env, capacity=config.facility.num_recovery_bays)
        self.icu_beds = simpy.Resource(self.env, capacity=config.facility.num_icu_beds)

        # Individual OR resources (each OR is a separate resource)
        self.operating_rooms = {
            i: simpy.Resource(self.env, capacity=1)
            for i in range(config.facility.num_operating_rooms)
        }

        # Staff pools (using simpy.FilterStore for specialty matching)
        self.surgeons = simpy.FilterStore(self.env)
        self.anaesthetists = simpy.FilterStore(self.env)
        self.preop_nurses = simpy.Resource(self.env, capacity=config.staff.num_preop_nurses)
        self.or_nurses = simpy.Resource(self.env, capacity=config.staff.num_or_nurses)
        self.recovery_nurses = simpy.Resource(self.env, capacity=config.staff.num_recovery_nurses)

        # Track patients and cases
        self.all_patients: List[Patient] = []
        self.scheduled_cases: List[ScheduledCase] = []

        # Metrics tracking
        self.metrics = {
            'or_utilization': defaultdict(list),  # OR_id -> list of (start, end, case_id)
            'preop_queue': [],  # (time, queue_length)
            'recovery_queue': [],  # (time, queue_length)
            'icu_queue': [],  # (time, queue_length)
            'completed_patients': [],
        }

        self._initialize_staff()
        self._generate_schedule()

    def _initialize_staff(self):
        """Initialize staff pools"""
        # Create surgeons
        for specialty, count in self.config.staff.num_surgeons.items():
            for i in range(count):
                surgeon = Surgeon(
                    name=f"{specialty.value.title()}_Surgeon_{i+1}",
                    specialty=specialty
                )
                self.surgeons.put(surgeon)

        # Create anaesthetists
        for i in range(self.config.staff.num_anaesthetists):
            anaesthetist = Anaesthetist(
                name=f"Anaesthetist_{i+1}",
                excluded_specialties=[]  # Could be configured
            )
            self.anaesthetists.put(anaesthetist)

    def _generate_schedule(self):
        """Generate the daily schedule for all ORs"""
        for or_number in range(self.config.facility.num_operating_rooms):
            specialty = self.config.or_assignments.get(or_number, Specialty.GENERAL)
            session_type = self.config.or_sessions.get(or_number, SessionType.ALL_DAY)

            session_start, session_end = self.config.get_session_times(session_type)

            # Generate case list for this OR session
            cases = self.data_generator.generate_case_list_for_or(
                or_number, specialty, session_type, session_start, session_end
            )

            # Create patients and scheduled cases
            current_time = session_start
            for position, (procedure_name, expected_duration, pathway) in enumerate(cases):
                patient = Patient(
                    specialty=specialty,
                    pathway=pathway,
                    procedure_name=procedure_name,
                    scheduled_or=or_number,
                    scheduled_start_time=current_time,
                    expected_procedure_duration=expected_duration,
                )

                scheduled_case = ScheduledCase(
                    patient=patient,
                    or_number=or_number,
                    position_in_list=position + 1,
                    session_type=session_type.value
                )

                self.all_patients.append(patient)
                self.scheduled_cases.append(scheduled_case)

                current_time += expected_duration

    def run(self):
        """Run the simulation"""
        # Start case management processes for each OR
        for or_number in range(self.config.facility.num_operating_rooms):
            self.env.process(self._manage_or_cases(or_number))

        # Run simulation
        sim_duration_minutes = self.config.sim_duration_days * 24 * 60
        self.env.run(until=sim_duration_minutes)

    def _manage_or_cases(self, or_number: int):
        """Manage the case list for a specific OR"""
        # Get cases for this OR
        or_cases = [
            case for case in self.scheduled_cases
            if case.or_number == or_number
        ]

        if not or_cases:
            return

        # Sort by position in list
        or_cases.sort(key=lambda x: x.position_in_list)

        # Process only the first case here
        # Subsequent cases are triggered by the previous patient's journey
        if or_cases:
            first_case = or_cases[0]
            patient = first_case.patient

            # First patient: send for at scheduled time minus advance time
            session_start = patient.scheduled_start_time
            send_for_time = max(0, session_start - self.config.session.FIRST_PATIENT_ADVANCE_TIME)
            yield self.env.timeout(send_for_time)

            # Start first patient journey (which will trigger subsequent patients)
            self.env.process(self._patient_journey(patient, first_case))

    def _patient_journey(self, patient: Patient, case: ScheduledCase):
        """Simulate a patient's journey through the system"""
        # Record sent for time
        patient.sent_for_time = self.env.now

        # 1. PRE-OP
        yield from self._preop_process(patient)

        # 2. OPERATING ROOM (will trigger next patient during surgery)
        yield from self._operating_room_process(patient, case)

        # 3. POST-OP (Recovery or ICU)
        if patient.pathway == PatientPathway.TO_ICU:
            yield from self._icu_process(patient)
        else:
            yield from self._recovery_process(patient)

        # 4. DISCHARGE
        patient.discharge_time = self.env.now
        self.metrics['completed_patients'].append(patient)

    def _preop_process(self, patient: Patient):
        """Pre-operative holding process"""
        patient.preop_arrival_time = self.env.now
        self.metrics['preop_queue'].append((self.env.now, len(self.preop_bays.queue)))

        # Request pre-op bay and nurse
        with self.preop_bays.request() as bay_req, \
             self.preop_nurses.request() as nurse_req:

            yield bay_req & nurse_req
            patient.preop_start_time = self.env.now

            # Pre-op duration
            duration = self.data_generator.get_preop_duration(
                self.config.timing.preop_mean,
                self.config.timing.preop_std
            )
            patient.actual_preop_duration = duration

            yield self.env.timeout(duration)
            patient.preop_end_time = self.env.now

    def _operating_room_process(self, patient: Patient, case: ScheduledCase):
        """Operating room process"""
        or_number = patient.scheduled_or

        # Request OR, surgeon, anaesthetist, and OR nurses
        with self.operating_rooms[or_number].request() as or_req:

            # Get surgeon and anaesthetist
            surgeon_filter = lambda s: s.specialty == patient.specialty
            anaesthetist_filter = lambda a: a.can_cover(patient.specialty)

            surgeon = yield self.surgeons.get(surgeon_filter)
            anaesthetist = yield self.anaesthetists.get(anaesthetist_filter)

            # Get OR nurses (need 2 per case typically, but using pool)
            nurse_req1 = self.or_nurses.request()
            nurse_req2 = self.or_nurses.request()

            yield or_req & nurse_req1 & nurse_req2

            patient.or_entry_time = self.env.now
            patient.surgery_start_time = self.env.now

            # Surgery duration
            duration = self.data_generator.get_procedure_duration(
                patient.specialty,
                patient.procedure_name
            )
            patient.actual_procedure_duration = duration

            # Record OR utilization
            start_time = self.env.now

            # Wait until surgeon signals "closing" (at ~85% of procedure)
            closing_trigger_time = duration * 0.85
            yield self.env.timeout(closing_trigger_time)

            # Trigger sending for next patient
            or_cases = [c for c in self.scheduled_cases if c.or_number == case.or_number]
            or_cases.sort(key=lambda x: x.position_in_list)
            current_case_idx = or_cases.index(case)

            if current_case_idx + 1 < len(or_cases):
                next_case = or_cases[current_case_idx + 1]
                next_patient = next_case.patient
                # Send for next patient (they will start their journey)
                self.env.process(self._patient_journey(next_patient, next_case))

            # Complete remaining surgery time
            remaining_time = duration - closing_trigger_time
            yield self.env.timeout(remaining_time)

            patient.surgery_end_time = self.env.now
            patient.or_exit_time = self.env.now

            # Record metrics
            self.metrics['or_utilization'][or_number].append(
                (start_time, self.env.now, patient.id)
            )

            # Release resources
            self.or_nurses.release(nurse_req1)
            self.or_nurses.release(nurse_req2)
            self.surgeons.put(surgeon)
            self.anaesthetists.put(anaesthetist)

    def _recovery_process(self, patient: Patient):
        """Recovery room process"""
        self.metrics['recovery_queue'].append((self.env.now, len(self.recovery_bays.queue)))

        # Request recovery bay and nurse
        with self.recovery_bays.request() as bay_req, \
             self.recovery_nurses.request() as nurse_req:

            yield bay_req & nurse_req
            patient.recovery_entry_time = self.env.now

            # Recovery duration
            duration = self.data_generator.get_recovery_duration(
                self.config.timing.recovery_mean,
                self.config.timing.recovery_std
            )
            patient.actual_recovery_duration = duration

            yield self.env.timeout(duration)
            patient.recovery_exit_time = self.env.now

    def _icu_process(self, patient: Patient):
        """ICU admission process"""
        self.metrics['icu_queue'].append((self.env.now, len(self.icu_beds.queue)))

        # Request ICU bed
        with self.icu_beds.request() as icu_req:
            yield icu_req
            patient.icu_entry_time = self.env.now

            # ICU patients stay in ICU (end of our tracking)
            # For simulation purposes, we'll consider them "complete" at ICU entry

    def get_results(self) -> Dict:
        """Return simulation results"""
        return {
            'patients': self.all_patients,
            'completed_patients': self.metrics['completed_patients'],
            'metrics': self.metrics,
            'config': self.config,
        }
