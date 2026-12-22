#!/usr/bin/env python3
"""Check that every Comfortzone entity used by the dashboards exists in the firmware."""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRMWARE = ROOT / "esphome/comfortzone-ex.yaml"
CARD = ROOT / "homeassistant/www/comfortzone/comfortzone-card.js"
DASHBOARDS = (
    ROOT / "homeassistant/comfortzone-dashboard.yaml",
    ROOT / "grafana/comfortzone-ex-dashboard.json",
)
PREFIX = "technikkeller_comfortzone_ex_"

# Component keys that are not sensors; text sensors are "sensor" in Home Assistant.
DOMAINS = {
    "compressor_running": "binary_sensor",
    "additional_heater_active": "binary_sensor",
    "hot_water_boost": "binary_sensor",
    "bus_online": "binary_sensor",
    "fan_speed_setting": "select",
    "hot_water_target_setting": "number",
    "room_setpoint_setting": "number",
    "hot_water_extra": "switch",
    "legionella": "switch",
}
ENTITY = r"(?:binary_sensor|sensor|select|number|switch)\.\w+"


def firmware_entities() -> set[str]:
    section = FIRMWARE.read_text(encoding="utf-8").split("\ncomfortzone_ex:\n", 1)[1]
    entities = set()
    for key, name in re.findall(r"^  (\w+):\n    name: (.+)$", section, re.MULTILINE):
        slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
        entities.add(f"{DOMAINS.get(key, 'sensor')}.{PREFIX}{slug}")
    return entities


def used_entities() -> dict[pathlib.Path, set[str]]:
    # The card inserts the prefix at runtime; its literals are 'domain.suffix'.
    card = {
        entity.replace(".", f".{PREFIX}", 1)
        for entity in re.findall(rf"'({ENTITY})'", CARD.read_text(encoding="utf-8"))
    }
    used = {CARD: card}
    for path in DASHBOARDS:
        used[path] = {
            entity
            for entity in re.findall(rf"\b{ENTITY}", path.read_text(encoding="utf-8"))
            if "comfortzone_ex_" in entity
        }
    return used


def main() -> int:
    available = firmware_entities()
    print(f"{FIRMWARE.relative_to(ROOT)}: {len(available)} entities")
    failed = not available
    for path, used in used_entities().items():
        missing = sorted(used - available)
        print(f"{path.relative_to(ROOT)}: {len(used)} used, {len(missing)} missing")
        for entity in missing:
            print(f"  missing: {entity}")
        failed = failed or bool(missing) or not used
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
