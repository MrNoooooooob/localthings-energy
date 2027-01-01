# Alpha 9.1 community pre-release gate — internal preparation

Target approved: `MrNoooooooob/localthings-energy`. Private review repository established; no public repository or release has been authorized.

- [x] Exact Alpha 9.1 runtime code preserved (except manifest repository metadata; original icon files added).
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
- [ ] **PUBLIC_APPROVAL:** Owner explicitly authorizes switching to public and publishing the prerelease. No automatic publication.
- [ ] Enable issues and private vulnerability reporting; add description and topics: home-assistant, hacs, samsung, energy, localthings, custom-component.
- [ ] **PRIVATE_CI:** On the private review repository, run the isolated Python matrix and hassfest; review actual results and resolve failures. The HACS action should be evaluated as far as private visibility permits. Never bypass a check to claim validation. Initial run: isolated tests passed on all three Python versions; HACS refused private visibility; hassfest reported manifest key order. Manifest key order corrected; recheck required.
- [ ] **PUBLIC_HACS:** Immediately after the owner-approved public alpha becomes available, run the real HACS validation and install the actual prerelease in an isolated test system. Fix any failures before broader announcement or recommending installation.
- [ ] **FRESH_SETUP:** Clean Home Assistant setup (one TV, multiple TV selection, duplicate prevention, consent, unknown version), genuine reconnect and unload. Limit public alpha scope to proven adapters; report live Bridge/Direct and wider firmware tests separately.
- [ ] **PROVENANCE:** Review upstream interaction and source provenance; retain any required third-party notices and verify distribution rights.
- [ ] Review live Bridge/Direct and upstream API/firmware matrix before claiming support.
- [ ] Independent physical reference measurements, including standby; no promotion of provisional statistics or claims of native W.
- [ ] If an explicitly authorized public alpha is approved, tag matching the manifest, create a GitHub **pre-release**, describe limitations, and enable user-selected test releases. Don't advertise a stable version. Add to HACS default catalog only after compatibility, support and validation criteria are met.

The public HACS step cannot be performed on the private repository (see the HACS general requirements below). The pre-publication gate therefore requires private CI, a clean manual installation of the exact source, scope/provenance review and explicit owner approval; the public HACS gate must pass before wider promotion.

Physical accuracy remains a stable-release gate; an explicitly approved experimental alpha must never claim accurate billing measurement. Public alpha is intended for experienced volunteer testers, not the broad release as a calibrated meter. A release must have a real repository URL/support channel. The root ZIP is a source review package; HACS downloads from the repository after publication, not this ZIP.

Official references: https://www.hacs.xyz/docs/publish/start/ , https://www.hacs.xyz/docs/publish/integration/ , https://www.hacs.xyz/docs/publish/include/ , https://contributors.home-assistant.io/core/integrations/manifest/ .
