# Operating Theatre Digital Twin Simulation

A discrete event simulation (DES) of a 12-room operating theatre complex with pre-operative holding area and recovery facilities, built using Python and SimPy.

## Overview

This simulation models a comprehensive operating theatre complex with:
- **12 Operating Rooms** with specialty assignments
- **6 Pre-operative holding bays**
- **10 Recovery bays**
- **30 ICU beds**

## Patient Pathways

The simulation supports three patient care pathways:

1. **Ward → Pre-op → OR → Recovery → Ward**
2. **Day Surgery → Pre-op → OR → Recovery → Discharge**
3. **Ward → Pre-op → OR → ICU**

## Surgical Specialties

The following specialties are modeled:
- Cardiac
- Thoracic
- General Surgery
- Vascular
- Cardiology
- Bronchoscopy
- Urology
- Orthopaedics
- Gastroenterology

## Features

### Realistic Scheduling
- AM sessions (08:00-13:00)
- PM sessions (13:00-18:00)
- All-day sessions (08:00-18:00)
- First patient sent 30 minutes before session start
- Subsequent patients sent when surgeon signals closing

### Staff Resources
- Configurable pools of surgeons (by specialty)
- Anaesthetists with specialty coverage
- Pre-op, OR, and recovery nurses

### Stochastic Elements
- Procedure durations follow LogNormal distributions
- Pre-op and recovery times are variable
- Realistic distributions based on surgical specialty

### Metrics & Analytics
- OR utilization by room and specialty
- Patient waiting times (pre-op, OR, recovery)
- Resource utilization (bays, beds, staff)
- Patient throughput by pathway
- Queue analysis and bottleneck identification
- Complete patient journey tracking

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Run the default simulation:

```bash
python main.py
```

### Custom Scenarios

Use the Python API to run custom scenarios:

```python
from main import run_custom_scenario

results, analyzer = run_custom_scenario(
    num_ors=12,
    num_preop_bays=6,
    num_recovery_bays=10,
    num_icu_beds=30,
    sim_days=1,
    random_seed=42
)

# Print report
print(analyzer.generate_report())

# Print visualization
print(analyzer.generate_simple_visualization())
```

### Advanced Configuration

Customize the simulation by modifying `config.py`:

```python
from config import SimulationConfig, Specialty, SessionType
from simulation import OperatingTheatreSimulation
from metrics import MetricsAnalyzer

# Create custom configuration
config = SimulationConfig(sim_duration_days=5)

# Modify OR assignments
config.or_assignments[0] = Specialty.CARDIAC
config.or_sessions[0] = SessionType.ALL_DAY

# Run simulation
sim = OperatingTheatreSimulation(config)
sim.run()

results = sim.get_results()
analyzer = MetricsAnalyzer(results)
```

## Output

The simulation provides:

1. **Comprehensive Text Report** including:
   - Patient throughput statistics
   - OR utilization by room
   - Resource utilization (pre-op, recovery, ICU)
   - Waiting time statistics (mean, median, percentiles)
   - Patient journey time analysis
   - Queue analysis and bottlenecks

2. **Simple Text-based Visualization**:
   - OR schedule timeline (Gantt-style)
   - Shows surgery blocks throughout the day

3. **Raw Data Access**:
   - Complete patient records with timestamps
   - Event logs and metrics for custom analysis

## Project Structure

```
.
├── config.py           # Configuration and parameters
├── entities.py         # Patient, Staff, and Case classes
├── data_generator.py   # Synthetic procedure time data
├── simulation.py       # Main SimPy DES engine
├── metrics.py          # Metrics collection and reporting
├── main.py            # Entry point and example usage
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

## Extending the Simulation

### Adding New Specialties

Edit `config.py`:

```python
class Specialty(Enum):
    # ... existing specialties ...
    NEUROSURGERY = "neurosurgery"  # Add new specialty
```

Then add procedure times in `data_generator.py`.

### Using Historical Data

Replace the synthetic data generator with real data:

```python
# In data_generator.py, modify get_procedure_duration()
def get_procedure_duration_from_csv(self, specialty, procedure_name):
    # Load from CSV/database
    df = pd.read_csv('historical_data.csv')
    # Fit distribution to historical data
    # Return sampled duration
```

### Adding New Metrics

Extend `metrics.py`:

```python
def calculate_custom_metric(self):
    # Your custom analysis
    pass
```

## References

This simulation is based on concepts from:
- Digital Twins in Perioperative Medicine
- Digital Twins for Operating Theatre Simulation

## License

[Add your license here]

## Authors

[Add author information]
