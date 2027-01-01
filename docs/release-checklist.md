# Alpha 9.2 community pre-release gate — internal preparation

Target approved: `MrNoooooooob/localthings-energy`. Private review repository established; initial alpha authorized only after agreed gates, separate visibility confirmation pending.

- [x] Alpha 9.1 source preserved as historical evidence; Alpha 9.2 adds the actual HA entry-state enum fix with regression test.
- [x] HA 2026.12.4 / LocalThings 0.45.0 documented from the tested installation; conservative HACS minimum 2026.12.4, not a compatibility promise for later releases.
- [x] Live upgrade/restart observation: approximately two hours; 17 new accepted energy reports, no gaps between the observed reports, no rejected/duplicates/dropped, no reconnects or failed subscriptions. No native W observed.
- [x] German/English setup, privacy, compatibility and support docs; issue forms and independent branding.
- [x] Bilingual original README diagrams and anonymized live-test charts, with explicit limitations and no private source data.
- [x] HACS manifest, single integration directory, own documented repository and issue URL; CI workflow definitions.
- [x] MIT license selected for the owner's code and standard LICENSE installed with public account handle; preserve applicable third-party notices. Full provenance review remains a release gate.
- [x] Original LocalThings Energy wordmarks in light/dark and standard/high-resolution variants, README header; original TV/bolt icon retained.
- [x] Bilingual demo dashboard and animated four-step setup illustration use synthetic data only.
- [x] Follow-up read-only live check: 23 accepted reports, both active Push channels, no observed diagnostic errors.
- [x] Isolated suite: 94/94 on Python 3.12 and 94/94 on Python 3.13. GitHub Actions also passed the isolated suite on Python 3.12, 3.13 and 3.14.
- [x] **PRIVATE_REVIEW:** Repository created privately; initial inspected 68-file tree uploaded and Git object identities verified.
- [ ] **PUBLIC_APPROVAL:** Owner on 2027-01-02 authorized initial alpha only after the remaining provenance and fresh HA checks pass. No automatic publication; review results and confirm visibility change before release.
- [x] Issues, description and six repository topics: home-assistant, hacs, samsung, energy, localthings, custom-component.
- [x] Compatibility issue label created.
- [ ] Verify private vulnerability reporting availability before announcement.
- [x] **PRIVATE_CI:** Corrected source passed [isolated Python matrix](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212946901) on Python 3.12/3.13/3.14 and [hassfest](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212946829). HACS explicitly refused private visibility on both runs; public HACS is a separate open gate. Duplicate translation warning strings remain unchanged; no validation bypass.
- [ ] **PUBLIC_HACS:** Immediately after the owner-approved public alpha becomes available, run the real HACS validation and install the actual prerelease in an isolated test system. Fix any failures before broader announcement or recommending installation.
- [x] **FRESH_SETUP:** Actual clean HA Core 2026.12.4 installation and setup with a synthetic LocalThings adapter passed [CI run](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215502097), including the entry-state fix, real config flow and sensors, consent, duplicate protection, simulated reconnect, unload/reload and journal persistence. 95 isolated tests. Real TV pairing/reconnect and live Bridge/Direct are separate open evidence gates.
- [x] **PROVENANCE:** Scoped source provenance and upstream MIT notice reviewed; original integration module bytes compared with preserved candidate; see [review](provenance-review.md). Further cross-version live transport tests remain open. No legal assurance of universal originality.
- [ ] Review live Bridge/Direct and upstream API/firmware matrix before claiming support.
- [ ] Independent physical reference measurements, including standby; no promotion of provisional statistics or claims of native W.
- [ ] If an explicitly authorized public alpha is approved, tag matching the manifest, create a GitHub **pre-release**, describe limitations, and enable user-selected test releases. Don't advertise a stable version. Add to HACS default catalog only after compatibility, support and validation criteria are met.

The public HACS step cannot be performed on the private repository (see the HACS general requirements below). The pre-publication gate therefore requires private CI, a clean manual installation of the exact source, scope/provenance review and explicit owner approval; the public HACS gate must pass before wider promotion.

Physical accuracy remains a stable-release gate; an explicitly approved experimental alpha must never claim accurate billing measurement. Public alpha is intended for experienced volunteer testers, not the broad release as a calibrated meter. A release must have a real repository URL/support channel. The root ZIP is a source review package; HACS downloads from the repository after publication, not this ZIP.

Official references: https://www.hacs.xyz/docs/publish/start/ , https://www.hacs.xyz/docs/publish/integration/ , https://www.hacs.xyz/docs/publish/include/ , https://contributors.home-assistant.io/core/integrations/manifest/ .
