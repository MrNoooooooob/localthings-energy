"""LocalThings Energy experimental average power calculation.

Native power is never replaced by calculated power.
Unverified energy semantics never unlock production.
"""

from dataclasses import dataclass
from decimal import Decimal, localcontext

D = Decimal

MAX_POWER = D("2000")
MAX_ENERGY = D("100000")
SENTINEL = D("65278")

TYPICAL_INTERVAL = 910
MIN_PLAUSIBLE_INTERVAL = 905
MAX_PLAUSIBLE_INTERVAL = 915

MAX_RECEIPT_AGE = 1200
MAX_MEASUREMENT_AGE = 2100
MIN_TIMESTAMP = 1600000000
MAX_TIMESTAMP = 4102444800


def valid_timestamp(value):
    return type(value) is int and MIN_TIMESTAMP <= value <= MAX_TIMESTAMP


def number(value):

    if type(value) not in (str, int, Decimal):
        return None

    try:
        if len(str(value)) > 80:
            return None

        result = D(value)

        if not result.is_finite():
            return None

        if result < 0:
            return None

        if len(result.as_tuple().digits) > 28:
            return None

        if abs(result.as_tuple().exponent) > 18:
            return None

        return result

    except (ValueError, TypeError, ArithmeticError):
        return None


@dataclass(frozen=True)
class PowerResult:
    native_w: Decimal | None = None
    average_w: Decimal | None = None
    experimental_w: Decimal | None = None

    source: str = "unavailable"
    quality: str = "unavailable"

    interval_seconds: int | None = None

    estimated: bool = False
    semantics_verified: bool = False
    window_verified: bool = False

    production_enabled: bool = False
    reason: str = "no_data"


def evaluate_power(
    *,
    energy_wh=None,
    native_w=None,
    previous_measured_ts=None,
    measured_ts=None,
    received_ts=None,
    now_ts=None,
    native_received_ts=None,
    semantics_verified=False,
    window_verified=False,
    window_seconds=None,
    experimental_enabled=False,
    typical_interval=TYPICAL_INTERVAL,
    conflicted=False,
):

    if conflicted is not False:
        return PowerResult(reason="conflict")

    if not valid_timestamp(now_ts):
        return PowerResult(reason="invalid_clock")

    native = number(native_w)

    if (
        native is not None
        and native != SENTINEL
        and native <= MAX_POWER
        and valid_timestamp(native_received_ts)
        and 0 <= now_ts - native_received_ts <= MAX_RECEIPT_AGE
    ):
        return PowerResult(
            native_w=native,
            source="native",
            quality="native",
            reason="native_measurement",
        )

    if not valid_timestamp(received_ts):
        return PowerResult(reason="missing_receipt_timestamp")

    if not (0 <= now_ts - received_ts <= MAX_RECEIPT_AGE):
        return PowerResult(reason="stale_receipt")

    if not valid_timestamp(measured_ts):
        return PowerResult(reason="invalid_measurement_timestamp")

    if measured_ts > received_ts:
        return PowerResult(reason="measurement_after_receipt")

    if now_ts - measured_ts > MAX_MEASUREMENT_AGE:
        return PowerResult(reason="stale_measurement")

    energy = number(energy_wh)

    if energy is None or energy == SENTINEL or energy > MAX_ENERGY:
        return PowerResult(reason="invalid_energy")

    if semantics_verified is True and window_verified is True:
        if type(window_seconds) is not int or not 1 <= window_seconds <= 86400:
            return PowerResult(reason="invalid_verified_window")

        with localcontext() as ctx:
            ctx.prec = 60

            watts = energy * D(3600) / D(window_seconds)

        if watts > MAX_POWER:
            return PowerResult(reason="power_out_of_range")

        return PowerResult(
            average_w=watts,
            source="verified_energy_window",
            quality="verified_average",
            interval_seconds=window_seconds,
            semantics_verified=True,
            window_verified=True,
            reason="verified_calculation",
        )

    if experimental_enabled is not True:
        return PowerResult(reason="experimental_disabled")

    if not valid_timestamp(previous_measured_ts):
        return PowerResult(reason="missing_previous_timestamp")

    interval = measured_ts - previous_measured_ts

    if interval <= 0:
        return PowerResult(reason="non_monotonic_timestamp")

    if not (
        type(typical_interval) is int
        and 60 <= typical_interval <= 1800
        and abs(interval - typical_interval) <= 5
    ):
        return PowerResult(interval_seconds=interval, reason="implausible_interval")

    with localcontext() as ctx:
        ctx.prec = 60

        watts = energy * D(3600) / D(interval)

    if watts > MAX_POWER:
        return PowerResult(reason="power_out_of_range")

    return PowerResult(
        experimental_w=watts,
        source="experimental_energy_interval",
        quality="unverified_average",
        interval_seconds=interval,
        estimated=True,
        reason="plausible_unverified_calculation",
    )


def preferred_power(native, outcome):
    """Pick a reading without representing a calculated average as native."""
    n = number(native)
    if n is not None and n != SENTINEL and n <= MAX_POWER:
        return n, "native", "native", False
    if outcome is not None:
        if outcome.average_w is not None and outcome.semantics_verified and outcome.window_verified:
            avg = outcome.average_w
            if isinstance(avg, D) and avg.is_finite() and 0 <= avg <= MAX_POWER:
                return avg, "verified_energy_window", "verified_average", False
        avg = outcome.experimental_w
        if isinstance(avg, D) and avg.is_finite() and 0 <= avg <= MAX_POWER and outcome.quality == "unverified_average":
            return avg, "experimental_energy_interval", "unverified_average", True
    return None, "unavailable", "unavailable", None


def display_power(value):
    """Bound UI sensor precision; preserve full precision in the calculation."""
    if value is None:
        return None
    return value.quantize(D("0.01"))
