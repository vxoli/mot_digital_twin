"""
Main entry point for the Operating Theatre Digital Twin Simulation

Usage:
    python main.py
"""

from config import SimulationConfig
from simulation import OperatingTheatreSimulation
from metrics import MetricsAnalyzer


def main():
    """Run the operating theatre simulation"""

    print("=" * 80)
    print("OPERATING THEATRE DIGITAL TWIN SIMULATION")
    print("=" * 80)
    print("\nInitializing simulation...")

    # Create configuration
    config = SimulationConfig(
        sim_duration_days=1,
        random_seed=42
    )

    # Print configuration summary
    print(f"\nSimulation Configuration:")
    print(f"  Duration: {config.sim_duration_days} day(s)")
    print(f"  Operating Rooms: {config.facility.num_operating_rooms}")
    print(f"  Pre-op Bays: {config.facility.num_preop_bays}")
    print(f"  Recovery Bays: {config.facility.num_recovery_bays}")
    print(f"  ICU Beds: {config.facility.num_icu_beds}")
    print(f"  Random Seed: {config.random_seed}")

    # Create and run simulation
    print("\nGenerating case schedules...")
    sim = OperatingTheatreSimulation(config)

    print(f"Total scheduled cases: {len(sim.scheduled_cases)}")
    print("\nRunning simulation...")

    sim.run()

    print("Simulation complete!")

    # Analyze results
    print("\nAnalyzing results...")
    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    # Generate and print report
    print("\n" + analyzer.generate_report())

    # Generate visualization
    print(analyzer.generate_simple_visualization())

    print("\n\nSimulation finished successfully!")
    print(f"Total patients processed: {len(results['completed_patients'])}")

    return results, analyzer


def run_custom_scenario(
    num_ors=12,
    num_preop_bays=6,
    num_recovery_bays=10,
    num_icu_beds=30,
    sim_days=1,
    random_seed=42
):
    """
    Run a custom simulation scenario with specified parameters

    Args:
        num_ors: Number of operating rooms
        num_preop_bays: Number of pre-op holding bays
        num_recovery_bays: Number of recovery bays
        num_icu_beds: Number of ICU beds
        sim_days: Simulation duration in days
        random_seed: Random seed for reproducibility

    Returns:
        Tuple of (results, analyzer)
    """
    config = SimulationConfig(
        sim_duration_days=sim_days,
        random_seed=random_seed
    )

    # Update facility configuration
    config.facility.num_operating_rooms = num_ors
    config.facility.num_preop_bays = num_preop_bays
    config.facility.num_recovery_bays = num_recovery_bays
    config.facility.num_icu_beds = num_icu_beds

    sim = OperatingTheatreSimulation(config)
    sim.run()

    results = sim.get_results()
    analyzer = MetricsAnalyzer(results)

    return results, analyzer


if __name__ == "__main__":
    results, analyzer = main()
