"""One independent stream per device. No network access."""

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from statistics import median

from .localthings_energy_power import (
    MAX_ENERGY,
    MAX_MEASUREMENT_AGE,
    MAX_RECEIPT_AGE,
    SENTINEL,
    PowerResult,
    evaluate_power,
    number,
    valid_timestamp,
)

HREF = "/energy/consumption/vs/0"
PREFIX = "x.com.samsung.da."


def timestamp(value):
    if type(value) is str:
        try:
            if value.isascii() and value.isdigit():
                value = int(value)
            else:
                dt = datetime.fromisoformat(value)
                if dt.tzinfo is None or dt.microsecond:
                    return None
                value = int(dt.timestamp())
        except (ValueError, OverflowError, OSError):
            return None
    return value if valid_timestamp(value) else None


def scaled(value, unit, base):
    if type(value) is float:
        value = str(value)
    if type(value) is str:
        value = value.strip().replace(",", ".")
    val = number(value)
    if val is None or val == SENTINEL or not isinstance(unit, str):
        return None
    factor = {base: 1, "k" + base: 1000}.get(unit.strip().lower())
    return val * factor if factor else None


@dataclass(frozen=True)
class Sample:
    wh: Decimal
    measured: int
    received: int


class Stream:
    def __init__(self, experimental=False):
        self.experimental = experimental
        self.gaps = deque(maxlen=6)
        self.interval = 910
        self.on_sample = None
        self.last = self.previous = None
        self.conflict = False
        self.accepted = self.duplicates = self.rejected = 0

    def ingest(self, value, unit, measured, received, now):
        wh = scaled(value, unit, "wh")
        m, r = timestamp(measured), timestamp(received)
        if (
            wh is None
            or wh > MAX_ENERGY
            or wh == SENTINEL
            or m is None
            or r is None
            or not valid_timestamp(now)
            or not m <= r <= now
            or now - r > MAX_RECEIPT_AGE
            or now - m > MAX_MEASUREMENT_AGE
        ):
            self.rejected += 1
            return "invalid_or_stale"
        if self.last:
            if m == self.last.measured:
                if wh != self.last.wh:
                    if not self.conflict and self.on_sample:
                        self.on_sample(self.last, True)
                    self.conflict = True
                    self.gaps.clear()
                    self.rejected += 1
                    return "conflict"
                self.duplicates += 1
                return "duplicate"
            if m < self.last.measured or r < self.last.received:
                self.rejected += 1
                return "out_of_order"
        self.previous = None if self.conflict else self.last
        if self.previous:
            self.gaps.append(m - self.previous.measured)
        self.last = Sample(wh, m, r)
        if self.on_sample:
            self.on_sample(self.last, False)
        self.conflict = False
        self.accepted += 1
        return "accepted"

    def observed_interval(self):
        """Actual last measurement spacing; never substitute configured cadence."""
        if self.previous is None or self.last is None or self.conflict:
            return None
        seconds = self.last.measured - self.previous.measured
        return seconds if seconds > 0 else None

    def cadence(self):
        if self.interval:
            return self.interval
        if len(self.gaps) < 3:
            return None
        recent = list(self.gaps)[-3:]
        center = int(median(recent))
        if 60 <= center <= 1800 and max(recent) - min(recent) <= 5:
            return center
        return None

    def result(self, now):
        if not self.last:
            return PowerResult()
        outcome = evaluate_power(
            typical_interval=self.cadence(),
            energy_wh=self.last.wh,
            measured_ts=self.last.measured,
            previous_measured_ts=self.previous.measured if self.previous else None,
            received_ts=self.last.received,
            now_ts=now,
            conflicted=self.conflict,
            experimental_enabled=self.experimental,
        )
        if outcome.reason == "implausible_interval" and self.cadence() is None:
            return PowerResult(reason="learning_interval")
        return outcome


def import_observation(stream, payload, *, received, now):
    """Use only pushes. Caller supplies the original batch receipt time."""
    if not isinstance(payload, dict):
        raise TypeError("invalid input")
    data = payload.get("service_response", payload)
    if (
        not isinstance(data, dict)
        or data.get("href") != HREF
        or data.get("truncated")
        or data.get("session_dropped")
        or not isinstance(data.get("notifications"), list)
    ):
        raise ValueError("wrong or incomplete observation")
    outcomes = []
    for item in data["notifications"]:
        rep = item.get("rep") if isinstance(item, dict) else None
        if not isinstance(rep, dict) or PREFIX + "cumulativePower" not in rep:
            outcomes.append("no_energy")
            continue
        outcomes.append(
            stream.ingest(
                rep.get(PREFIX + "cumulativePower"),
                rep.get(PREFIX + "cumulativeUnit"),
                rep.get(PREFIX + "cumulativeDateUTC"),
                received,
                now,
            )
        )
    return outcomes
