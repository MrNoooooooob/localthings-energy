# LocalThings Energy 2027.1.0-alpha.1 — compatibility candidate

Calendar versioning aligns the release series with LocalThings 2027.1.0. The independent companion remains experimental.

- Exact compatibility profile for LocalThings 2027.1.0 following review of the upstream coordinator, ObserveManager and transport API. Existing 0.44.0/0.45.0 profiles remain; unknown releases still fail closed.
- The previous automatic setup enum fix is included. Existing config entries and journal layout are unchanged.
- Existing Direct-mode entries and manual observation also refuse unreviewed adapter versions.
- 101 isolated tests pass locally, including exact-version gating, reuse of upstream-owned relations, synthetic reconnect and existing Direct-entry safety.
- Local deployment package was tested with an isolated fake configuration-check command: both successful update and intentional post-copy check failure restored the expected file checksums. No real Home Assistant restart is simulated by that test.
- New real-Core synthetic-fixture CI, physical TV observation and end-to-end HACS installation remain release gates. No native watts or validated billing totals are claimed. No user data is included.

The source review is against the official [2027.1.0 tag](https://github.com/mbillow/localthings/tree/2027.1.0). Private APIs still require testing with the installed version.
