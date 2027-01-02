# Guided setup — Alpha 9.2

## Prerequisites
A television already configured and authorized in LocalThings, with Home Assistant's LocalThings entry loaded. This wizard does not register Samsung appliances or obtain keys. If LocalThings still needs an OwnerPSK, follow the upstream owner's documentation. Keep credentials and backup data private.

## Setup
1. Open Settings → Devices & services → Add integration → LocalThings Energy.
2. Select an eligible television (a single candidate is automatically selected).
3. Confirm the recommended source. When there are multiple TVs, repeat the wizard per device. This keeps individual config entries, entity IDs and journals intact.
4. Optionally select provisional average power. The default is off. New entries learn the interval from multiple consistent timestamps. Calculated average is not native instantaneous power.
5. For experimental Push or Direct reads, review the warning and explicitly confirm.
6. View the new device's diagnostics, data source, native power, preferred power, and reported energy. If readings have not arrived, wait for the reporting interval rather than creating duplicate entries.

Bridge is preferred when the expected upstream energy and both timestamp sensors are present and enabled. A registry match is capability evidence, not proof of actual live measurement. When upstream has its own TV energy handler, do not compete with it: enable the necessary upstream sensors. If no passive source exists, a known adapter (0.44.0, 0.45.0 or the source-reviewed 2027.1.0 candidate profile) is required; the wizard checks already-cached energy-resource availability, existing session, and available supported methods. Push is preferred over Direct when both are eligible. No network probe or subscription is created by the wizard; only the selected runtime may begin reads after confirmation.
If a TV is unavailable or the source changes, the wizard stops without creating an entry. Enable the TV and check LocalThings, then restart setup. If all TVs are already configured, use their existing entries. Existing options and measurement journals are not rewritten during upgrade.

Advanced options retain interval, poll, tariff and legacy import settings. A new active source switch requires confirmation. No tariff is selected at initial setup and confirmed energy statistics remain locked.
See the upstream [LocalThings documentation](https://github.com/mbillow/localthings) for initial device setup. For actual power validation, see [reference validation](reference-validation.md).

## Scope
TVs only; other devices, unknown experimental adapter versions and ambiguous sources are not automatically enrolled. Public HACS publication and full fresh-device live UI setup tests remain pending. See [the compatibility matrix](compatibility.md) and [installation roadmap](../README.md).
