# LocalThings Energy 2027.1.0-alpha.1 — experimental prerelease

Calendar versioning aligns the release series with LocalThings 2027.1.0. The independent companion remains experimental.

- Exact compatibility profile for LocalThings 2027.1.0 following review of the upstream coordinator, ObserveManager and transport API. Existing 0.44.0/0.45.0 profiles remain; unknown releases still fail closed.
- The previous automatic setup enum fix is included. Existing config entries and journal layout are unchanged.
- Existing Direct-mode entries and manual observation also refuse unreviewed adapter versions.
- 101 isolated tests pass locally, including exact-version gating, reuse of upstream-owned relations, synthetic reconnect and existing Direct-entry safety.
- Real HA Core synthetic-fixture CI, HACS validation and hassfest passed. After upgrading two existing TVs, both Push subscriptions received a new energy report with journal continuity and no reported rejection, duplicate or subscription error in the checked snapshot. The power calculation correctly withheld a result across the upgrade gap. Extended live stability, genuine reconnect, full HACS installation and independent physical reference validation remain open. No native watts or validated billing totals are claimed. No user data is included.


# Changes — 0.1.0-alpha.9.2 (Community alpha)

- Fix device discovery on actual Home Assistant: ConfigEntryState.LOADED is an enum, not a string. Existing entries and journals are unchanged.
- Add a regression test for the enum and an offline clean-setup test using official HA Core 2026.12.4 with a synthetic LocalThings adapter. This is not a hardware pairing or physical measurement validation.
- Document reviewed upstream source and MIT notice. Isolated suite: 95 tests.

# Changes — 0.1.0-alpha.9.1 (Community pre-release preparation)

- Replace deprecated device registry mapping iteration with public entry-scoped lookup; preserve legacy multi-entry ambiguity checks.
- Track metadata-only messages without extending measurement freshness or counting them as samples. Direct reads stay at the configured polling interval for valid metadata-only responses.
- Keep the last published valid preferred-power value and original timestamps only as a historical diagnostic during the running integration. Freshness and transport failure still invalidate the current reading; conflicts retire corresponding historical interval evidence.
- Expose attachment, successful reattachment count and subscription failures. No additional device connections or queries are introduced by the diagnostics.
- The calculation, journal schema, migration, source resolution, entity IDs and confirmed-statistics gate are unchanged. Costs and physical validation remain deferred.
- 94 isolated tests. Live upgrade/restart observation completed on two TVs: 17 accepted reports, no missed observed intervals or diagnostic errors. Genuine reconnect and fresh-device setup remain pending.

- Added community documentation, HACS metadata, original brand icon and CI/issue templates without changing the tested runtime code. Bilingual setup and aggregate live-test diagrams are included; the chart data does not contain household consumption. Added the project's own light/dark wordmarks and README banner; no runtime behavior change. The MIT license is prepared; public release remains pending. Added original bilingual animated setup guide and synthetic dashboard illustration. Follow-up read-only snapshot: 23 accepted reports, both Push channels receiving, no observed diagnostic errors.

# Changes — 0.1.0-alpha.9.0 RC (Community Setup Edition)

- Discover eligible unconfigured LocalThings televisions from the existing registry and cached resource capabilities, never by scanning or pairing.
- Preselect one eligible device, present a model-independent selection list for several.
- Prefer passive Bridge; offer experimental Push/Direct only with known adapter and present capability. Explicitly confirm active reads. Revalidate at final submission.
- Preserve one config entry per device, existing unique IDs, options, journal paths and all Alpha 8.1 calculation modules.
- Auto-learn observed interval for new devices only. Costs, legacy migration and unverified calculation are opt-in.
- German and English setup, duplicate prevention, useful wait/unsupported-device messages.
- 77 isolated tests: 33 earlier plus 44 new discovery and wizard regressions.
- No repository publication or live Alpha 9 flow test yet.

# Changes — 0.1.0-alpha.8.1 RC

- Fix native-only messages suppressing still-fresh cumulative evidence and energy-only messages clearing still-fresh native power. Explicit invalid fields invalidate only their own channel; transport/resource failure still fails closed.
- Display actual interval spacing, not the configured cadence; missing samples remain gaps.
- Round calculated display W to 0.01 W, without rounding accumulated energy or native data.
- Expose measurement/receipt timestamps on the raw energy sensor, report measurement delay and separate connection, energy and preferred-source quality.
- Clear stale power-jump flags after recovery or missing power.
- Preserve Alpha 8 safety gates, entity IDs, the existing independent-verification tools and tariff policy.
- 33 isolated tests, including 13 new regression tests.

# Changes — 0.1.0-alpha.8 RC

- Native-first preferred power, with source, quality, estimate status and timestamps.
- No native impersonation, stale synthetic values or automatic promotion to verified statistics.
- Confirmed-statistics gate stays closed until independent reference and release review.
- Preserve migration receipts when legacy files disappear or a device is re-added.
- Add private reference capture, timestamp-window comparison, and synthetic regression tests.
- No device credentials, local journals, household configuration or history in this package.
