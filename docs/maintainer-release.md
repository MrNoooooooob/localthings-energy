# Maintainer release runbook

## Target configuration (prepare privately, not an instruction to publish)

- Repository: `MrNoooooooob/localthings-energy`.
- Initial visibility: private.
- Description: Local energy observations for Samsung TVs already configured in LocalThings for Home Assistant.
- Topics: `home-assistant`, `hacs`, `samsung`, `energy`, `localthings`, `custom-component`.
- Brand assets: the standard and high-resolution logo variants are in the integration's `brand/` folder; the README banner is in `docs/media/brand-header.png`.
- License: MIT; use the existing root LICENSE file. Do not substitute upstream author notices if copied source requires attribution.
- Default branch: main. Enable issues, private vulnerability reporting and normal pull-request checks. Create issue labels `bug` and `compatibility`.
- Do not upload Home Assistant journals, configs, backups, logs, credentials or other local directories.
- For release notes, use [the prepared draft](release-notes-alpha.9.1.md).

## 1. Local review only

From the extracted **source-package root**, run:

```bash
python3 -B -m unittest discover -s tests -v
python3 -B tools/check_release.py
python3 -B tools/check_release.py --publication
```

The last check intentionally fails until the mandatory release gates are manually reviewed and signed off. Do not edit checkboxes to satisfy a test. Review the [compatibility matrix](compatibility.md), [security policy](../SECURITY.md), [upstream attribution](../THIRD_PARTY.md) and [full checklist](release-checklist.md). Use a clean export; never commit Home Assistant's configuration directory.

## 2. Private review after permission to upload

Create a private repository and verify its visibility before uploading the inspected source. No tags, public release, or announcement at this stage. Run the GitHub Actions workflows; review the full isolated Python matrix and hassfest results. HACS validation may be limited by private visibility. Test a clean **manual** installation using only the exact integration directory in a separate HA instance. Verify device selection, cancellations, duplicate handling, consent, missing sources, valid readings, genuine interruption/recovery and unload, without disturbing an existing household's working system. Record only non-identifying outcomes.

## 3. Initial public alpha after explicit owner approval

Only after all pre-publication gates are satisfied:
- Prepare a draft prerelease with version **0.1.0-alpha.9.1** (or the matching updated manifest version if source fixes are necessary). Include the known limitations; keep it marked as a prerelease, not a stable version.
- Switch visibility only with separate explicit owner approval. Publish the approved prerelease; run the official HACS action again where required and test the actual download, installation and setup with a separate Home Assistant instance.
- Use the HACS custom-repository category Integration. HACS expects a public repository and GitHub releases for release-based versions; see [HACS publication requirements](https://www.hacs.xyz/docs/publish/start/) and [integration requirements](https://www.hacs.xyz/docs/publish/integration/).
- Record the actual CI/HACS and fresh setup evidence. If installation fails, investigate before inviting users; never claim compatibility or broad availability while the failure remains unresolved.

## 4. Wider announcement gate

```bash
python3 -B tools/check_release.py --announcement
```

Review this output alongside real CI/HACS results and the approved release's exact files. Public alpha is for experienced volunteers, not billing or production energy totals. A broad stable release still needs independent reference measurement, timestamp-window semantics, additional models/firmware, supported-source compatibility and documented support. No automatic release or announcement is implemented.
