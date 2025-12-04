import yaml
from collections import OrderedDict
import sys

# ---------- Loader / Dumper to preserve order ----------
def ordered_loader():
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

# ---------- Convert a single entity ----------
def convert_single_entity(entity_id, config, flat=False):
    """
    Convert a single legacy template entity to the new format.
    If flat=True, it is a flat platform (no domain key)
    """
    try:
        new_item = OrderedDict()

        # Map fields ending with _template to new keys
        for key, val in config.items():
            if key.endswith("_template"):
                new_key = key.replace("_template", "")
                new_item[new_key] = one_line(val)
            elif key != "friendly_name":
                new_item[key] = val  # Copy other fields as-is

        # friendly_name -> name
        if "friendly_name" in config:
            new_item["name"] = config["friendly_name"]

        # default_entity_id only for nested sensors, not flat platforms
        if not flat and entity_id:
            new_item["default_entity_id"] = f"sensor.{entity_id}"

        return new_item

    except Exception:
        return None

# ---------- Detect domain (platform type) ----------
def detect_domain(legacy_dict):
    """
    Detect the domain (platform type) from the first key of the legacy YAML.
    Returns the domain as string, or None if not found.
    """
    first_key = next(iter(legacy_dict))
    if first_key in ['alarm_control_panel', ' binary_sensor', ' cover', ' fan', ' light', ' lock', ' sensor', ' switch', ' vacuum', ' weather']:
        return first_key
    return None

# ---------- Convert the entire legacy YAML ----------
def convert_legacy_to_modern(legacy_yaml):
    modern_list = []
    total = 0
    converted = 0
    failed = []

    domain = detect_domain(legacy_yaml)

    if domain:
        # Nested structure with domain key
        entities = legacy_yaml[domain] if isinstance(legacy_yaml[domain], dict) else legacy_yaml
        for entity_id, config in entities.items():
            total += 1
            item = convert_single_entity(entity_id, config, flat=False)
            if item:
                modern_list.append(item)
                converted += 1
            else:
                failed.append(entity_id)
        modern_yaml = OrderedDict({"template": OrderedDict({domain: modern_list})})
    else:
        # Flat structure
        for entity_id, config in legacy_yaml.items():
            if isinstance(config, dict):
                total += 1
                item = convert_single_entity(entity_id, config, flat=True)
                if item:
                    modern_list.append(item)
                    converted += 1
                else:
                    failed.append(entity_id)
        modern_yaml = OrderedDict({"template": modern_list})

    return modern_yaml, total, converted, failed

# ---------- Main program ----------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python convert_legacy_to_modern_cli.py <legacy_yaml_file>")
        sys.exit(1)

    input_file = sys.argv[1]

    try:
        with open(input_file, "r", encoding="utf-8") as file:
            legacy_yaml = yaml.load(file, Loader=ordered_loader())
    except Exception as e:
        print(f"Error reading file '{input_file}': {e}")
        sys.exit(1)

    modern_yaml, total, converted, failed = convert_legacy_to_modern(legacy_yaml)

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

    print("===== Conversion Summary =====")
    print(f"Total entities found: {total}")
    print(f"Entities successfully converted: {converted}")
    print(f"Entities failed to convert: {len(failed)}")
    if failed:
        print("List of entities that failed conversion:")
        for f in failed:
            print(f" - {f}")
    else:
        print("✔ All entities were successfully converted!")
