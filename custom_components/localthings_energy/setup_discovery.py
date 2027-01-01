"""Read-only setup discovery and source recommendations.

No credential access, device I/O, network scans, service calls or subscriptions.
Private upstream introspection is restricted to the already-supported profiles.
"""
from collections.abc import Mapping
from dataclasses import dataclass

from .localthings_energy_push import PROFILES
from .localthings_energy_sources import resolve
from .localthings_energy_stream import HREF


@dataclass(frozen=True)
class Candidate:
    device_id: str
    name: str
    source_entry_id: str
    sources: tuple[str, ...]
    status: str

    @property
    def recommended(self):
        return self.sources[0] if self.sources else None


def source_entries(device, upstream):
    """Match the current registry model or the legacy multi-entry registry."""
    primary = getattr(device, "config_entry_id", None)
    if primary:
        ids = {primary}
    else:
        ids = set(getattr(device, "config_entries", ()) or ())
    return [entry for entry in upstream if entry.entry_id in ids]


def configured_devices(energy_entries):
    """Respect both existing unique IDs and entry-data device IDs, even disabled."""
    return {
        device_id
        for e in energy_entries
        for device_id in (getattr(e, "unique_id", None), e.data.get("device"))
        if isinstance(device_id, str)
    }


def _is_tv(entries, get_state):
    for e in entries:
        if e.disabled_by is not None or not e.entity_id.startswith("media_player."):
            continue
        if any(getattr(e, key, None) == "tv" for key in ("device_class", "original_device_class")):
            return True
        state = get_state(e.entity_id)
        if state is not None and state.attributes.get("device_class") == "tv":
            return True
    return False


def _device_name(device):
    return str(device.name_by_user or device.name or device.model or "TV")


def inspect_device(device, entries, upstream, coordinators, version, has_read_service, get_state):
    """Describe support, not successful measurements. Never start a connection."""
    owners = source_entries(device, upstream)
    if len(owners) != 1 or getattr(device, "disabled_by", None) is not None:
        return None
    owner = owners[0]
    scoped = [
        e for e in entries
        if e.device_id == device.id
        and e.platform == "localthings"
        and getattr(e, "config_entry_id", None) == owner.entry_id
    ]
    if not _is_tv(scoped, get_state):
        return None
    name = _device_name(device)
    def result(sources=(), status="unavailable"):
        return Candidate(device.id, name, owner.entry_id, tuple(sources), status)

    state = getattr(owner, "state", None)
    if getattr(state, "value", state) != "loaded":
        return result(status="waiting_localthings")
    # Bridge is passive and takes precedence even with a newer upstream.
    bridge = resolve(scoped, device.id)
    if bridge:
        return result(("bridge",), "bridge_ready")
    # Use a known adapter with an already-loaded LocalThings entry only.
    if version not in PROFILES:
        return result(status="unsupported_version")
    if not isinstance(coordinators, Mapping):
        return result(status="unsupported_api")
    c = coordinators.get(owner.entry_id)
    if c is None:
        return result(status="waiting_localthings")
    try:
        # When upstream has its own TV energy handler, do not compete with it.
        if hasattr(c, "tv_energy"):
            return result(status="bridge_sensors_missing")
        if not callable(getattr(c, "has_href", None)):
            return result(status="unsupported_api")
        # In the supported profiles has_href only reads cached/advertised resources.
        if c.has_href(HREF) is not True:
            return result(status="energy_resource_missing")
        session = getattr(c, "_session", None)
        if session is None:
            return result(status="waiting_session")
        obs = getattr(c, "_observe", None)
        push_ready = (
            bool(getattr(session, "supports_observe", False))
            and callable(getattr(session, "subscribe", None))
            and callable(getattr(session, "unsubscribe", None))
            and hasattr(c, "_session_lock")
            and callable(getattr(c, "_retire_debug_relation", None))
            and obs is not None
            and all(callable(getattr(obs, k, None)) for k in (
                "reserve_tap", "release_tap", "start_tap", "coordinator_observes"
            ))
            and hasattr(obs, "_notify_cond")
        )
    except Exception:  # noqa: BLE001 - upstream private properties must fail closed
        return result(status="unsupported_api")
    modes = (("push",) if push_ready else ()) + (("direct",) if has_read_service else ())
    return result(modes, "active_ready" if modes else "unsupported_api")


def inventory(devices, entries_for_device, upstream, energy_entries, coordinators, version,
              has_read_service, get_state):
    """Return all eligible TV candidates, including unsupported ones for explanations."""
    registered = configured_devices(energy_entries)
    rows = []
    for device in devices:
        if len(source_entries(device, upstream)) != 1 or getattr(device, "disabled_by", None) is not None:
            continue
        candidate = inspect_device(device, entries_for_device(device.id), upstream,
                                   coordinators, version, has_read_service, get_state)
        if candidate is not None:
            rows.append((candidate, candidate.device_id in registered))
    return sorted(rows, key=lambda row: (row[0].name.casefold(), row[0].device_id))


def labels(candidates):
    """Readable deterministic labels despite duplicate user-defined names."""
    used = set()
    out = {}
    for c in candidates:
        label, n = c.name, 1
        while label in used:
            n += 1
            label = f"{c.name} ({n})"
        out[c.device_id] = label
        used.add(label)
    return out


def abort_reason(rows):
    if not rows:
        return "no_compatible_tv"
    if all(configured for _, configured in rows):
        return "all_configured"
    reasons = {c.status for c, configured in rows if not configured}
    if len(reasons) == 1:
        return next(iter(reasons))
    return "no_ready_tv"
