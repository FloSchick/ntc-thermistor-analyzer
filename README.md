# NTC Thermistor Analyzer

A Python tool for comparing NTC thermistor sensors — originally built to find replacement sensors for a Ducati engine temperature sensor (3kΩ, β=3840).

Given a replacement sensor with different characteristics, it simulates what temperature the ECU would display and quantifies the error across a temperature range.

## What it does

- Models NTC sensors using the **beta equation** or **lookup table interpolation**
- Supports **parallel sensor combinations**
- Plots resistance curves, ECU readings, and temperature offset errors
- Generates a tabular summary of offsets per degree

## Usage

```bash
pipenv install
pipenv run python ntc.py
```

Requires Python 3.13.

## Defining sensors

```python
# Beta model
sensor = NTC("My Sensor", beta=3977, R25=6800, tolerance_pct=5.0)

# Lookup table
sensor = NTC("My Sensor", temp_res_pairs=[(-40, 44981), (0, 5707), (25, 2000), ...])

# Parallel combination
combined = NTC.parallel_combination("Parallel", sensor_a, sensor_b)
```

Set `sensors_to_compare` and `temperature_range` in the `__main__` block to run the analysis.