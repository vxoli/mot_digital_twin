"""
Metrics collection and analysis for the Operating Theatre Simulation
"""
import numpy as np
from typing import List, Dict, Tuple
from collections import defaultdict
from entities import Patient
from config import SimulationConfig, PatientPathway


class MetricsAnalyzer:
    """Analyze and report simulation metrics"""

    def __init__(self, results: Dict):
        self.patients: List[Patient] = results['patients']
        self.completed_patients: List[Patient] = results['completed_patients']
        self.metrics = results['metrics']
        self.config: SimulationConfig = results['config']

    def calculate_or_utilization(self) -> Dict[int, float]:
        """Calculate utilization rate for each OR"""
        utilization = {}
        sim_duration = self.config.sim_duration_days * 24 * 60  # Total minutes

        for or_number, usage_periods in self.metrics['or_utilization'].items():
            total_used_time = sum(end - start for start, end, _ in usage_periods)

            # Get session duration for this OR
            session_type = self.config.or_sessions.get(or_number)
            if session_type:
                session_start, session_end = self.config.get_session_times(session_type)
                available_time = session_end - session_start
            else:
                available_time = sim_duration

            utilization[or_number] = (total_used_time / available_time * 100) if available_time > 0 else 0

        return utilization

    def calculate_waiting_times(self) -> Dict[str, Dict[str, float]]:
        """Calculate waiting time statistics"""
        wait_stats = {
            'preop_wait': [],
            'or_wait': [],
            'recovery_wait': [],
        }

        for patient in self.completed_patients:
            waits = patient.get_wait_times()
            for wait_type, wait_time in waits.items():
                if wait_time is not None:
                    wait_stats[wait_type].append(wait_time)

        # Calculate statistics
        results = {}
        for wait_type, times in wait_stats.items():
            if times:
                results[wait_type] = {
                    'mean': np.mean(times),
                    'median': np.median(times),
                    'std': np.std(times),
                    'min': np.min(times),
                    'max': np.max(times),
                    'p95': np.percentile(times, 95),
                }
            else:
                results[wait_type] = {
                    'mean': 0, 'median': 0, 'std': 0,
                    'min': 0, 'max': 0, 'p95': 0
                }

        return results

    def calculate_throughput(self) -> Dict[str, int]:
        """Calculate patient throughput by pathway"""
        throughput = defaultdict(int)

        for patient in self.completed_patients:
            throughput[patient.pathway.value] += 1
            throughput['total'] += 1

        return dict(throughput)

    def calculate_resource_utilization(self) -> Dict[str, float]:
        """Calculate utilization for different resources"""
        sim_duration = self.config.sim_duration_days * 24 * 60

        # Pre-op bay utilization
        preop_capacity = self.config.facility.num_preop_bays
        preop_patient_minutes = sum(
            p.actual_preop_duration for p in self.completed_patients
            if p.actual_preop_duration is not None
        )
        preop_utilization = (preop_patient_minutes / (preop_capacity * sim_duration) * 100)

        # Recovery bay utilization
        recovery_capacity = self.config.facility.num_recovery_bays
        recovery_patients = [
            p for p in self.completed_patients
            if p.pathway != PatientPathway.TO_ICU and p.actual_recovery_duration is not None
        ]
        recovery_patient_minutes = sum(p.actual_recovery_duration for p in recovery_patients)
        recovery_utilization = (recovery_patient_minutes / (recovery_capacity * sim_duration) * 100)

        # ICU utilization (patients who went to ICU)
        icu_patients = [p for p in self.completed_patients if p.pathway == PatientPathway.TO_ICU]
        icu_admissions = len(icu_patients)

        return {
            'preop_utilization': preop_utilization,
            'recovery_utilization': recovery_utilization,
            'icu_admissions': icu_admissions,
        }

    def calculate_bottlenecks(self) -> Dict[str, List[Tuple[float, int]]]:
        """Identify bottleneck times by analyzing queue lengths"""
        return {
            'preop_queue': self.metrics['preop_queue'],
            'recovery_queue': self.metrics['recovery_queue'],
            'icu_queue': self.metrics['icu_queue'],
        }

    def get_patient_journey_stats(self) -> Dict[str, Dict[str, float]]:
        """Calculate statistics for patient journey times"""
        total_times = []
        preop_times = []
        or_times = []
        recovery_times = []

        for patient in self.completed_patients:
            total_time = patient.get_total_time()
            if total_time is not None:
                total_times.append(total_time)

            if patient.actual_preop_duration is not None:
                preop_times.append(patient.actual_preop_duration)

            if patient.actual_procedure_duration is not None:
                or_times.append(patient.actual_procedure_duration)

            if patient.actual_recovery_duration is not None:
                recovery_times.append(patient.actual_recovery_duration)

        def calc_stats(times):
            if times:
                return {
                    'mean': np.mean(times),
                    'median': np.median(times),
                    'std': np.std(times),
                    'min': np.min(times),
                    'max': np.max(times),
                }
            return {'mean': 0, 'median': 0, 'std': 0, 'min': 0, 'max': 0}

        return {
            'total_journey_time': calc_stats(total_times),
            'preop_duration': calc_stats(preop_times),
            'or_duration': calc_stats(or_times),
            'recovery_duration': calc_stats(recovery_times),
        }

    def generate_report(self) -> str:
        """Generate a comprehensive text report"""
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("OPERATING THEATRE DIGITAL TWIN - SIMULATION REPORT")
        report_lines.append("=" * 80)
        report_lines.append("")

        # Configuration summary
        report_lines.append("CONFIGURATION:")
        report_lines.append(f"  Simulation Duration: {self.config.sim_duration_days} day(s)")
        report_lines.append(f"  Operating Rooms: {self.config.facility.num_operating_rooms}")
        report_lines.append(f"  Pre-op Bays: {self.config.facility.num_preop_bays}")
        report_lines.append(f"  Recovery Bays: {self.config.facility.num_recovery_bays}")
        report_lines.append(f"  ICU Beds: {self.config.facility.num_icu_beds}")
        report_lines.append("")

        # Throughput
        report_lines.append("PATIENT THROUGHPUT:")
        throughput = self.calculate_throughput()
        report_lines.append(f"  Total Patients Processed: {throughput.get('total', 0)}")
        for pathway, count in throughput.items():
            if pathway != 'total':
                report_lines.append(f"    {pathway}: {count}")
        report_lines.append("")

        # OR Utilization
        report_lines.append("OPERATING ROOM UTILIZATION:")
        or_util = self.calculate_or_utilization()
        for or_num in sorted(or_util.keys()):
            specialty = self.config.or_assignments.get(or_num, "Unknown")
            session = self.config.or_sessions.get(or_num, "Unknown")
            report_lines.append(
                f"  OR {or_num:2d} ({specialty.value:15s}, {session.value:7s}): "
                f"{or_util[or_num]:5.1f}%"
            )
        report_lines.append(f"  Average OR Utilization: {np.mean(list(or_util.values())):.1f}%")
        report_lines.append("")

        # Resource Utilization
        report_lines.append("RESOURCE UTILIZATION:")
        resource_util = self.calculate_resource_utilization()
        report_lines.append(f"  Pre-op Area: {resource_util['preop_utilization']:.1f}%")
        report_lines.append(f"  Recovery Area: {resource_util['recovery_utilization']:.1f}%")
        report_lines.append(f"  ICU Admissions: {resource_util['icu_admissions']}")
        report_lines.append("")

        # Waiting Times
        report_lines.append("WAITING TIMES (minutes):")
        wait_times = self.calculate_waiting_times()
        for wait_type, stats in wait_times.items():
            report_lines.append(f"  {wait_type.replace('_', ' ').title()}:")
            report_lines.append(f"    Mean: {stats['mean']:.1f}, Median: {stats['median']:.1f}, "
                              f"Std: {stats['std']:.1f}")
            report_lines.append(f"    Min: {stats['min']:.1f}, Max: {stats['max']:.1f}, "
                              f"95th percentile: {stats['p95']:.1f}")
        report_lines.append("")

        # Patient Journey Times
        report_lines.append("PATIENT JOURNEY TIMES (minutes):")
        journey_stats = self.get_patient_journey_stats()
        for journey_type, stats in journey_stats.items():
            report_lines.append(f"  {journey_type.replace('_', ' ').title()}:")
            report_lines.append(f"    Mean: {stats['mean']:.1f}, Median: {stats['median']:.1f}, "
                              f"Std: {stats['std']:.1f}")
        report_lines.append("")

        # Bottlenecks
        report_lines.append("QUEUE ANALYSIS (Peak Queue Lengths):")
        bottlenecks = self.calculate_bottlenecks()
        for queue_name, queue_data in bottlenecks.items():
            if queue_data:
                max_queue = max(length for _, length in queue_data)
                avg_queue = np.mean([length for _, length in queue_data])
                report_lines.append(f"  {queue_name.replace('_', ' ').title()}:")
                report_lines.append(f"    Peak: {max_queue}, Average: {avg_queue:.1f}")
        report_lines.append("")

        report_lines.append("=" * 80)

        return "\n".join(report_lines)

    def generate_simple_visualization(self) -> str:
        """Generate simple text-based visualization of OR schedule"""
        viz_lines = []
        viz_lines.append("\nOPERATING ROOM SCHEDULE VISUALIZATION:")
        viz_lines.append("(Each '=' represents 30 minutes of surgery)\n")

        # Time scale (8:00 to 18:00)
        time_labels = "Time:  08:00   09:00   10:00   11:00   12:00   13:00   14:00   15:00   16:00   17:00   18:00"
        viz_lines.append(time_labels)
        viz_lines.append("       " + "|" * 20)

        for or_num in range(self.config.facility.num_operating_rooms):
            if or_num in self.metrics['or_utilization']:
                specialty = self.config.or_assignments.get(or_num, "Unknown")
                usage_periods = self.metrics['or_utilization'][or_num]

                # Create timeline (8:00 to 18:00 = 600 minutes = 20 half-hour blocks)
                timeline = [' '] * 20

                for start, end, patient_id in usage_periods:
                    # Convert to blocks (30 min each, starting at 8:00 = 480 min)
                    start_block = int((start - 480) / 30)
                    end_block = int((end - 480) / 30)

                    for block in range(max(0, start_block), min(20, end_block + 1)):
                        timeline[block] = '='

                timeline_str = ''.join(timeline)
                viz_lines.append(f"OR {or_num:2d} ({specialty.value:12s}): {timeline_str}")

        return "\n".join(viz_lines)
