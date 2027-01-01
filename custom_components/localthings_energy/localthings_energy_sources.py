"""Resolve a complete set of live sensors from the selected device only."""


def resolve(entries, device):
    keys = ("energy_wh", "energy_kwh", "measurement_time", "received_time")
    found = {}
    for entry in entries:
        if (
            entry.device_id != device
            or entry.platform != "localthings"
            or entry.disabled_by is not None
            or not entry.entity_id.startswith("sensor.")
        ):
            continue
        for key in keys:
            if entry.unique_id.endswith("_tv_energy_" + key):
                if key in found:
                    return None
                found[key] = entry.entity_id
    ids = (
        found.get("energy_wh") or found.get("energy_kwh"),
        found.get("measurement_time"),
        found.get("received_time"),
    )
    return ids if all(ids) and len(set(ids)) == 3 else None
