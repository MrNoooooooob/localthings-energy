# Contributing to LocalThings Energy

Thank you for testing this independent extension. The initial goal is reliable TV energy acquisition, not universal appliance support.

- Read [installation and known limitations](README.md) before testing.
- Run `python3 -B -m unittest discover -s tests -v` and `python3 -B tools/check_release.py` from the repository root.
- Submit one focused change per pull request. Keep entity IDs, journal data and freshness/quality rules compatible; explain migrations and rollback.
- Use only synthetic fixtures or deliberately anonymized aggregate compatibility evidence. Do not copy appliance credentials, user backups, local configuration, logs or journals into the repository.
- Report LocalThings device pairing and transport bugs upstream where appropriate. This extension must not create additional authentication sessions, circumvent authorization or replace upstream LocalThings.
- A new model or firmware is not automatically supported merely because a TV is recognized. Use the compatibility report template with version, source, setup behavior, counts and limitations.
- Native power means native power from the device. Experimental interval means remain separately labeled. Missing values may not be replaced with a constant or zero. Production energy statistics remain gated.
- Before a change to an active transport, demonstrate cleanup on stop, cancellation, rebind and failure using synthetic tests and a consenting test device.
- Licensing and public contributions require the repository owner's final license approval. This preparation package is not an invitation to distribute a private draft.
