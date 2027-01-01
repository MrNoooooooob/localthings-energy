# Independent reference measurement protocol

**Goal:** validate the semantics of energy reported by each TV and the actual window boundaries against a separate meter, not against another conversion of the same Samsung data. A comparison is only evidence for the tested device, firmware, meter and setup.

## Physical setup

Use a properly rated, commercially manufactured energy-measuring smart plug (or a suitable independent plug-in meter). Power off the TV normally before connecting; follow both manufacturers' instructions. Connect only the TV, not the soundbar, console, router or a multi-device power strip. Keep the plug powered; do not remotely cut mains. Record the TV model/firmware and meter model, energy resolution and accuracy specification. A plug with 1 Wh counter resolution can be too coarse for short standby windows.

## Acquisition

Keep the TV and meter on the same correctly synchronized Home Assistant clock. The metric from the meter is the *cumulative* energy in Wh or kWh, not Samsung's own sensor. Verify the reference meter actually reports often enough for timestamp alignment. Record at least ten minutes before the first full TV window and until the last reported timestamp plus the candidate window length. Run for at least 3 hours (longer if the data has gaps); obtain at least 8 contiguous TV reports. Use distinct phases of ordinary viewing, standby and transitions. Note actual times of changes. For standby, run a separate sufficiently long interval to accumulate several times the meter's energy resolution; if it is too low, report inconclusive. Keep a log of physical connection and meter configuration changes, and reject runs where another load, restart, clock change or meter reset interferes.

Optional local capture via Python 3:
```bash
python3 tools/capture_reference.py \
  --url https://YOUR-HOME-ASSISTANT \
  --diagnose sensor.YOUR_TV_DIAGNOSE \
  --energy sensor.YOUR_TV_REPORTED_ENERGY \
  --meter sensor.YOUR_INDEPENDENT_METER_ENERGY \
  --meter-model "YOUR METER MODEL" \
  --resolution-wh 1 --max-w 500 --hours 3 \
  --confirm-tv-only --out reference-private.json
```
Replace all placeholders with the actual setup and choose conservative maximum power and genuine meter resolution. Enter a Home Assistant access token privately at the prompt. No token is written to the file. Use HTTPS with valid TLS; if only a trusted local HTTP interface exists, adding `--allow-http` explicitly accepts unencrypted LAN transport. Run capture on a Mac/PC, not a Home Assistant SSH app lacking Python. Stop if reference samples are not valid. The script does not change devices or automate a power transition. Time sampling uses local UTC; synchronize the capture host. For a manually collected file, follow the input format below.

## Offline comparison

```bash
python3 tools/validate_reference.py reference-private.json --output comparison-private.json
```

Input JSON structure (illustrative, not a passing dataset):
```json
{
  "reference": {"meter_model":"Example meter","independent":true,"tv_only":true,"resolution_wh":1,"maximum_power_w":500},
  "tv_samples":[{"measured_unix":1798730000,"received_unix":1798730900,"energy_wh":"25.0","conflicted":false}],
  "reference_samples":[{"observed_unix":1798730000,"reported_unix":1798730000,"counter_wh":1000.0}]
}
```

The comparator:
- Rejects duplicate/out-of-order times, counter resets, sentinel values and conflicted data.
- Requires at least 8 TV samples and regular 60–1800 second cadence.
- Compares the same interior TV records under both timestamp hypotheses: measurement timestamp at end of interval vs start of interval.
- Requires independent reference endpoints within 10 seconds, no observation gaps >30 seconds, and actual meter reports no older than 30 seconds; otherwise inconclusive.
- Uses engineering screening tolerance of the greater of 10% or a conservative allowance for counter resolution and time-alignment uncertainty. This is a chosen beta criterion, not a regulatory accuracy specification. Check the meter's published uncertainty separately.
- Requires load variation and at least three reference-resolved windows; a constant load cannot discriminate timestamp semantics. A uniquely supported hypothesis with at least two failing windows under the competing hypothesis is required for a comparison pass.
- Always reports standby certification and production enablement false. Extended standby assessment and independent review remain separate.

Share only anonymized summary metrics with other testers. Do not share token, entity IDs, raw household history or connection information. A failed/inconclusive comparison must not be hidden or treated as a measured zero.
