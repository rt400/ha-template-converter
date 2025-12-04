import yaml
from collections import OrderedDict
import sys

# ---------- Loader / Dumper to preserve order ----------
def ordered_loader():
    """YAML loader that preserves the order of keys."""
    class OrderedLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader, node):
        loader.flatten_mapping(node)
        return OrderedDict(loader.construct_pairs(node))

    OrderedLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
        construct_mapping
    )
    return OrderedLoader

def ordered_dumper():
    """YAML dumper that preserves the order of keys."""
    class OrderedDumper(yaml.Dumper):
        pass

    def represent_ordered_dict(dumper, data):
        return dumper.represent_mapping(
            yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
            data.items()
        )

    OrderedDumper.add_representer(OrderedDict, represent_ordered_dict)
    return OrderedDumper

# ---------- Function to make state one line ----------
def one_line(s: str) -> str:
    """Convert multi-line string to single line by removing extra whitespace."""
    return " ".join(s.split())

class OneLineDumper(ordered_dumper()):
    """Dumper that forces all scalar values to be one line."""
    def represent_scalar(self, tag, value, style=None):
        return super().represent_scalar(tag, value, style='')

# ---------- Convert a single sensor ----------
def convert_single_sensor(entity_id, config):
    """
    Convert a single legacy template sensor to the new format.
    Returns an OrderedDict or None if conversion fails.
    """
    try:
        new_item = OrderedDict()

        if "unit_of_measurement" in config:
            new_item["unit_of_measurement"] = config["unit_of_measurement"]

        new_item["default_entity_id"] = f"sensor.{entity_id}"

        if "friendly_name" in config:
            new_item["name"] = config["friendly_name"]

        if "value_template" in config:
            state_val = config["value_template"]
            # Preserve original quotes, single line only
            state_val = one_line(state_val)
            new_item["state"] = state_val
        else:
            return None  # Cannot convert without value_template

        if "icon_template" in config:
            icon_val = config["icon_template"]
            new_item["icon"] = one_line(icon_val)

        if "attribute_templates" in config:
            attrs = OrderedDict()
            for key, val in config["attribute_templates"].items():
                attrs[key] = one_line(val)
            new_item["attributes"] = attrs

        return new_item

    except Exception:
        return None

# ---------- Detect domain (sensor type) ----------
def detect_domain(legacy_dict):
    """
    Detect the domain (sensor type) from the first key of the legacy YAML.
    Returns the domain as string, or None if not found.
    """
    first_key = next(iter(legacy_dict))
    if first_key in ["sensor", "binary_sensor", "switch", "number", "select", "input_boolean"]:
        return first_key
    return None

# ---------- Convert the entire legacy YAML ----------
def convert_legacy_to_modern(legacy_yaml):
    """
    Convert the full legacy YAML dictionary to modern format.
    Returns:
        modern_yaml: OrderedDict with converted sensors
        total: total number of sensors found
        converted: number of successfully converted sensors
        failed: list of sensor IDs that failed conversion
    """
    modern_list = []
    total = 0
    converted = 0
    failed = []

    domain = detect_domain(legacy_yaml)

    if domain:
        # Entities under a clear domain (sensor, binary_sensor, etc.)
        for entity_id, config in legacy_yaml[domain].items():
            total += 1
            item = convert_single_sensor(entity_id, config)
            if item:
                modern_list.append(item)
                converted += 1
            else:
                failed.append(entity_id)
    else:
        # Flat structure without domain
        for entity_id, config in legacy_yaml.items():
            if isinstance(config, dict) and "value_template" in config:
                total += 1
                item = convert_single_sensor(entity_id, config)
                if item:
                    modern_list.append(item)
                    converted += 1
                else:
                    failed.append(entity_id)

    # Build the final structure
    if domain:
        modern_yaml = OrderedDict({
            "template": OrderedDict({
                domain: modern_list
            })
        })
    else:
        modern_yaml = OrderedDict({
            "template": modern_list
        })

    return modern_yaml, total, converted, failed

# ---------- Main program ----------
if __name__ == "__main__":
    # Check for command-line argument
    if len(sys.argv) < 2:
        print("Usage: python convert_legacy_to_modern_cli.py <legacy_yaml_file>")
        sys.exit(1)

    input_file = sys.argv[1]

    # Load legacy YAML
    try:
        with open(input_file, "r", encoding="utf-8") as file:
            legacy_yaml = yaml.load(file, Loader=ordered_loader())
    except Exception as e:
        print(f"Error reading file '{input_file}': {e}")
        sys.exit(1)

    # Convert
    modern_yaml, total, converted, failed = convert_legacy_to_modern(legacy_yaml)

    # Write output
    output_file = "modern.yaml"
    try:
        with open(output_file, "w", encoding="utf-8") as file:
            yaml.dump(
                modern_yaml,
                file,
                allow_unicode=True,
                sort_keys=False,
                Dumper=OneLineDumper
            )
    except Exception as e:
        print(f"Error writing file '{output_file}': {e}")
        sys.exit(1)

    # Print summary
    print("===== Conversion Summary =====")
    print(f"Total sensors found: {total}")
    print(f"Sensors successfully converted: {converted}")
    print(f"Sensors failed to convert: {len(failed)}")

    if failed:
        print("List of sensors that failed conversion:")
        for f in failed:
            print(f" - {f}")
    else:
        print("✔ All sensors were successfully converted!")
