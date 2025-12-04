# Home Assistant Legacy Template Converter (Experimental)

> ⚠️ **Experimental Tool – Use at your own risk**  
> Always backup your YAML configuration before using this tool. The author takes no responsibility for any issues.

---

## Overview

A Python script to automatically convert legacy Home Assistant template sensors to the new format:

- `value_template` → `state` (single line, preserves original quotes)  
- `friendly_name` → `name`  
- `icon_template` → `icon`  
- `attribute_templates` → `attributes`  
- Preserves the original order of entities  
- Detects sensor type (`sensor`, `binary_sensor`, `switch`, etc.) from the first line of the YAML  
- Command-line interface for specifying the input YAML file  
- Generates a modern YAML file ready to use in Home Assistant

---

## Requirements

- Python 3.7+  
- PyYAML (`pip install pyyaml`)  

---

## Usage

1. Prepare a YAML file with your **legacy Home Assistant template sensors**.  
2. Make sure the **first line specifies the sensor type** (domain), for example:

```yaml
sensor:
  2nd_boiler_calc_monthly:
    friendly_name: "2nd Floor Boiler Monthly Consumption"
    value_template: "{{(states('sensor.2nd_boiler_monthly_running_time') | float(0) * 1.08) | round(2)}}"
    unit_of_measurement: "₪"
```

⚠️ Make sure to enter the correct domain (sensor, binary_sensor, etc.) as the first key.

Run the script from the command line:

```yaml
python convert_legacy_to_modern_cli.py legacy.yaml
```

The script will generate a file called modern.yaml with the converted templates.

## Output Example
Input (legacy):
```yaml
sensor:
  1st_boiler_calc_monthly:
    friendly_name: "1st Floor Boiler Monthly Consumption"
    value_template: "{{(states('sensor.1st_boiler_monthly_running_time') | float(0) * 1.05) | round(2)}}"
    unit_of_measurement: "₪"
  2nd_boiler_calc_monthly:
    friendly_name: "2nd Floor Boiler Monthly Consumption"
    value_template: "{{(states('sensor.2nd_boiler_monthly_running_time') | float(0) * 1.08) | round(2)}}"
    unit_of_measurement: "₪"
  living_room_temperature:
    friendly_name: "Living Room Temperature"
    value_template: "{{ states('sensor.living_room_temp_raw') | float(0) }}"
    unit_of_measurement: "°C"

```

Output (modern):
```yaml
template:
  sensor:
    - unit_of_measurement: "₪"
      default_entity_id: sensor.1st_boiler_calc_monthly
      name: 1st Floor Boiler Monthly Consumption
      state: "{{(states('sensor.1st_boiler_monthly_running_time') | float(0) * 1.05) | round(2)}}"
    - unit_of_measurement: "₪"
      default_entity_id: sensor.2nd_boiler_calc_monthly
      name: 2nd Floor Boiler Monthly Consumption
      state: "{{(states('sensor.2nd_boiler_monthly_running_time') | float(0) * 1.08) | round(2)}}"
    - unit_of_measurement: "°C"
      default_entity_id: sensor.living_room_temperature
      name: Living Room Temperature
      state: "{{ states('sensor.living_room_temp_raw') | float(0) }}"

```

## Conversion Summary

When the script finishes, it will print a summary including:

- **Total sensors found** – the total number of entities detected in your legacy YAML file.
- **Sensors successfully converted** – the number of sensors that were successfully migrated to the new format.
- **Sensors failed to convert** – a list of sensors that could not be converted due to missing or unsupported fields.

This summary helps you quickly identify which entities may require manual adjustments after conversion.

---

## Important Notes

- This is an **experimental tool**. Use at your own risk.
- The script **does not validate the logic** of your templates — it only converts the syntax to the new format.
- Always **backup your legacy YAML file** before running the script.
- Ensure your legacy YAML file contains only entities you intend to convert.
- If a template fails conversion, it will appear in the printed list at the end of the run.

---

## License

MIT License – Free to use, modify, and distribute.
