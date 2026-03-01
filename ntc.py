import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

class NTC:
    def __init__(self, name, beta=None, R25=None, temp_res_pairs=None, tolerance_pct=0.0):
        self.name = name
        self.beta = beta
        self.R25 = R25
        self.tolerance_pct = tolerance_pct
        
        if temp_res_pairs:
            temps, res = zip(*temp_res_pairs)
            self.temp_res_interp = interp1d(temps, res, kind='linear', fill_value='extrapolate')
            self.use_table = True
            self.temp_res_pairs = temp_res_pairs
        else:
            self.use_table = False
    
    def resistance(self, temp_c):
        if self.use_table:
            return self.temp_res_interp(temp_c)
        else:
            T = temp_c + 273.15
            T25 = 25 + 273.15
            return self.R25 * np.exp(self.beta * (1/T - 1/T25))

    def resistance_range(self, temp_c):
        base = self.resistance(temp_c)
        tol = self.tolerance_pct / 100.0
        return base * (1 - tol), base * (1 + tol)
    
    def temperature(self, resistance):
        # Inverse calculation for beta model, approx only if beta used
        if self.use_table:
            # Approximate inverse for table lookup using nearest value
            temps, res = zip(*self.temp_res_pairs)
            res = np.array(res)
            idx = np.abs(res - resistance).argmin()
            return temps[idx]
        else:
            T25 = 25 + 273.15
            invT = 1/self.beta * np.log(resistance/self.R25) + 1/T25
            T = 1/invT
            return T - 273.15
        
    @staticmethod
    def parallel_resistance(R1, R2):
        """Calculate parallel resistance of two values or arrays"""
        return 1 / (1/R1 + 1/R2)
    
    @classmethod
    def parallel_combination(cls, name, ntc1, ntc2, tolerance_pct=0.0):
        """Return an NTC representing the parallel combination of ntc1 and ntc2"""
        # We assume both sensors cover the same temperature range for interpolation or beta mode
        # Create a new object using table interpolation of combined resistance
        temps = np.linspace(-50, 150, 201)  # fine sampling
        
        res1 = np.array([ntc1.resistance(t) for t in temps])
        res2 = np.array([ntc2.resistance(t) for t in temps])
        parallel_res = cls.parallel_resistance(res1, res2)
        
        temp_res_pairs = list(zip(temps, parallel_res))
        return cls(name, temp_res_pairs=temp_res_pairs, tolerance_pct=tolerance_pct)

def plot_sensors(sensors, original_sensor, temp_range, plot_temperature_difference=True):
    temps = np.array(temp_range)
    
    plt.figure(figsize=(12, 8))
    
    # Plot resistance curves
    plt.subplot(2, 1, 1)
    for sensor in sensors + [original_sensor]:
        res = np.array([sensor.resistance(t) for t in temps])
        plt.plot(temps, res, label=sensor.name)
        if sensor.tolerance_pct:
            res_min = np.array([sensor.resistance_range(t)[0] for t in temps])
            res_max = np.array([sensor.resistance_range(t)[1] for t in temps])
            plt.fill_between(temps, res_min, res_max, alpha=0.15)
    plt.title("NTC Resistance vs Temperature")
    plt.xlabel("Temperature (°C)")
    plt.ylabel("Resistance (Ohm)")
    plt.legend()
    plt.grid(True)
    
    # Plot effect on ECU reading when replacing the original sensor
    plt.subplot(2, 2, 3)
    plt.plot(temps, temps, 'k--', label="Real Temperature")
    
    for sensor in sensors:
        sensor_res = np.array([sensor.resistance(t) for t in temps])
        ecu_readings = np.array([original_sensor.temperature(r) for r in sensor_res])
        plt.plot(temps, ecu_readings, label=f"With {sensor.name} replacement")
        if sensor.tolerance_pct:
            res_min = np.array([sensor.resistance_range(t)[0] for t in temps])
            res_max = np.array([sensor.resistance_range(t)[1] for t in temps])
            ecu_min = np.array([original_sensor.temperature(r) for r in res_min])
            ecu_max = np.array([original_sensor.temperature(r) for r in res_max])
            plt.fill_between(temps, ecu_min, ecu_max, alpha=0.15)
    
    plt.title("ECU Reading with Replacement NTC")
    plt.xlabel("Actual Temperature (°C)")
    plt.ylabel("ECU Temperature Reading (°C)")
    plt.legend()
    plt.grid(True)
    
    # Plot temperature difference if requested
    if plot_temperature_difference:
        plt.subplot(2, 2, 4)
        for sensor in sensors:
            sensor_res = np.array([sensor.resistance(t) for t in temps])
            ecu_readings = np.array([original_sensor.temperature(r) for r in sensor_res])
            diff = temps - ecu_readings
            plt.plot(temps, diff, label=f"{sensor.name} Offset")
            if sensor.tolerance_pct:
                res_min = np.array([sensor.resistance_range(t)[0] for t in temps])
                res_max = np.array([sensor.resistance_range(t)[1] for t in temps])
                ecu_min = np.array([original_sensor.temperature(r) for r in res_min])
                ecu_max = np.array([original_sensor.temperature(r) for r in res_max])
                diff_min = temps - ecu_max
                diff_max = temps - ecu_min
                plt.fill_between(temps, diff_min, diff_max, alpha=0.15)
        plt.title("Temperature Offset Due to Replacement NTC")
        plt.xlabel("Actual Temperature (°C)")
        plt.ylabel("Temperature Offset (°C)")
        plt.legend()
        plt.grid(True)
    plt.tight_layout()
    plt.show()

def generate_table(sensors, original_sensor, temp_range):
    temps = np.array(temp_range)
    rows = []
    for t in temps:
        row = {'Temp (°C)': t, 'Original ECU (°C)': t}
        for sensor in sensors:
            sensor_resistance = sensor.resistance(t)
            ecu_reading = original_sensor.temperature(sensor_resistance)
            row[f"{sensor.name} ECU (°C)"] = ecu_reading
            row[f"{sensor.name} Offset (°C)"] = t - ecu_reading
        rows.append(row)
    return rows

def print_table(rows):
    # Print a simple table to console
    headers = rows[0].keys()
    header_line = "| " + " | ".join(headers) + " |"
    print(header_line)
    print("|" + "|".join(["-" * (len(h)+2) for h in headers]) + "|")
    for row in rows:
        print("| " + " | ".join(f"{row[h]:.2f}" if isinstance(row[h], float) else str(row[h]) for h in headers) + " |")

if __name__ == "__main__":
    # Define original sensor (3kΩ, beta 3840)
    original = NTC("Original Ducati 3kΩ β=3840", beta=3840, R25=3000, tolerance_pct=1.0)
    
    # Define other sensors
    
    sensor_ntc_822JG1K = NTC("NTC 822JG1K Table", beta=3892, R25=8200, tolerance_pct=1.0)


    sensor_NTCLE100E3682GB0 = NTC("NTC NTCLE100E3682GB0 Table", beta=3977, R25=6800, tolerance_pct=5.0)
    sensor_ntc_682JG1K = NTC("NTC 682JG1K Table", beta=3892, R25=6800, tolerance_pct=10)

    sensor_RL1004_4019_103_D1 = NTC("NTC RL1004-4019 103 D1 Table", beta=4073, R25=7000, tolerance_pct=10)
    
    sensor_RL1007 = NTC("NTC RL1007 Table", beta=3972, R25=7500, tolerance_pct=10)


    sensors_to_compare = [ sensor_NTCLE100E3682GB0]
    
    # Set temperature range to test
    temperature_range = list(range(0, 30))
    
    # Plot sensor behaviors
    plot_sensors(sensors_to_compare, original, temperature_range, plot_temperature_difference=True)
    
    # Generate and print table
    table_data = generate_table(sensors_to_compare, original, temperature_range)
    print_table(table_data)
