"""
Example scenarios for the Operating Theatre Digital Twin Simulation
"""

from config import SimulationConfig, Specialty, SessionType
from simulation import OperatingTheatreSimulation
from metrics import MetricsAnalyzer
from main import run_custom_scenario


def example_1_basic():
    """Example 1: Run basic simulation with default configuration"""
    print("\n" + "=" * 80)
    print("EXAMPLE 1: Basic Simulation")
    print("=" * 80)

    config = SimulationConfig(sim_duration_days=1, random_seed=42)
    sim = OperatingTheatreSimulation(config)
    sim.run()

    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    print(analyzer.generate_report())
    print(analyzer.generate_simple_visualization())


def example_2_custom_resources():
    """Example 2: Run simulation with custom resource configuration"""
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Custom Resources (Smaller Theatre Complex)")
    print("=" * 80)

    # Smaller theatre: 8 ORs, 4 pre-op bays, 6 recovery bays
    results, analyzer = run_custom_scenario(
        num_ors=8,
        num_preop_bays=4,
        num_recovery_bays=6,
        num_icu_beds=20,
        sim_days=1,
        random_seed=42
    )

    print(analyzer.generate_report())


def example_3_multi_day():
    """Example 3: Run multi-day simulation"""
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Multi-day Simulation (5 days)")
    print("=" * 80)

    results, analyzer = run_custom_scenario(
        num_ors=12,
        num_preop_bays=6,
        num_recovery_bays=10,
        num_icu_beds=30,
        sim_days=5,
        random_seed=42
    )

    print(analyzer.generate_report())


def example_4_custom_schedule():
    """Example 4: Custom OR schedule configuration"""
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Custom OR Schedule (All AM sessions)")
    print("=" * 80)

    config = SimulationConfig(sim_duration_days=1, random_seed=42)

    # Configure all ORs for AM sessions only
    for or_num in range(config.facility.num_operating_rooms):
        config.or_sessions[or_num] = SessionType.AM

    sim = OperatingTheatreSimulation(config)
    sim.run()

    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    print(analyzer.generate_report())
    print(analyzer.generate_simple_visualization())


def example_5_specialty_focus():
    """Example 5: Focus on specific specialty"""
    print("\n" + "=" * 80)
    print("EXAMPLE 5: Cardiac Surgery Focus")
    print("=" * 80)

    config = SimulationConfig(sim_duration_days=1, random_seed=42)

    # Assign more ORs to cardiac surgery
    config.or_assignments = {
        0: Specialty.CARDIAC,
        1: Specialty.CARDIAC,
        2: Specialty.CARDIAC,
        3: Specialty.CARDIAC,
        4: Specialty.THORACIC,
        5: Specialty.THORACIC,
        6: Specialty.VASCULAR,
        7: Specialty.GENERAL,
        8: Specialty.GENERAL,
        9: Specialty.ORTHOPAEDICS,
        10: Specialty.ORTHOPAEDICS,
        11: Specialty.UROLOGY,
    }

    # All-day sessions for cardiac
    for i in range(4):
        config.or_sessions[i] = SessionType.ALL_DAY

    sim = OperatingTheatreSimulation(config)
    sim.run()

    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    print(analyzer.generate_report())

    # Analyze cardiac cases specifically
    cardiac_patients = [p for p in results['completed_patients']
                       if p.specialty == Specialty.CARDIAC]
    print(f"\nCardiac Surgery Statistics:")
    print(f"  Total Cardiac Cases: {len(cardiac_patients)}")

    icu_patients = [p for p in cardiac_patients if p.icu_entry_time is not None]
    print(f"  Cardiac -> ICU: {len(icu_patients)}")


def example_6_analyze_bottlenecks():
    """Example 6: Identify system bottlenecks"""
    print("\n" + "=" * 80)
    print("EXAMPLE 6: Bottleneck Analysis (Limited Pre-op Capacity)")
    print("=" * 80)

    # Create bottleneck with limited pre-op bays
    results, analyzer = run_custom_scenario(
        num_ors=12,
        num_preop_bays=3,  # Reduced from 6
        num_recovery_bays=10,
        num_icu_beds=30,
        sim_days=1,
        random_seed=42
    )

    print(analyzer.generate_report())

    # Analyze pre-op bottleneck
    bottlenecks = analyzer.calculate_bottlenecks()
    preop_queue = bottlenecks['preop_queue']

    if preop_queue:
        import numpy as np
        queue_lengths = [length for _, length in preop_queue]
        print(f"\nPre-op Queue Analysis:")
        print(f"  Peak Queue: {max(queue_lengths)}")
        print(f"  Average Queue: {np.mean(queue_lengths):.1f}")
        print(f"  Queue > 5: {sum(1 for q in queue_lengths if q > 5)} times")


def example_7_patient_pathway_analysis():
    """Example 7: Analyze patient pathways"""
    print("\n" + "=" * 80)
    print("EXAMPLE 7: Patient Pathway Analysis")
    print("=" * 80)

    config = SimulationConfig(sim_duration_days=1, random_seed=42)
    sim = OperatingTheatreSimulation(config)
    sim.run()

    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    # Analyze by pathway
    from config import PatientPathway
    import numpy as np

    print("\nDetailed Pathway Analysis:")
    for pathway in PatientPathway:
        pathway_patients = [p for p in results['completed_patients']
                          if p.pathway == pathway]

        if pathway_patients:
            total_times = [p.get_total_time() for p in pathway_patients
                          if p.get_total_time() is not None]

            print(f"\n{pathway.value}:")
            print(f"  Count: {len(pathway_patients)}")
            if total_times:
                print(f"  Avg Total Time: {np.mean(total_times):.1f} min")
                print(f"  Min/Max Time: {np.min(total_times):.1f} / {np.max(total_times):.1f} min")


if __name__ == "__main__":
    import sys

    examples = {
        '1': example_1_basic,
        '2': example_2_custom_resources,
        '3': example_3_multi_day,
        '4': example_4_custom_schedule,
        '5': example_5_specialty_focus,
        '6': example_6_analyze_bottlenecks,
        '7': example_7_patient_pathway_analysis,
    }

    if len(sys.argv) > 1:
        example_num = sys.argv[1]
        if example_num in examples:
            examples[example_num]()
        else:
            print(f"Unknown example: {example_num}")
            print(f"Available examples: {', '.join(examples.keys())}")
    else:
        print("Operating Theatre Simulation - Examples")
        print("=" * 80)
        print("\nUsage: python examples.py <example_number>\n")
        print("Available examples:")
        print("  1 - Basic simulation with default configuration")
        print("  2 - Custom resources (smaller theatre complex)")
        print("  3 - Multi-day simulation (5 days)")
        print("  4 - Custom OR schedule (all AM sessions)")
        print("  5 - Specialty focus (cardiac surgery)")
        print("  6 - Bottleneck analysis (limited pre-op capacity)")
        print("  7 - Patient pathway analysis")
        print("\nExample: python examples.py 1")
