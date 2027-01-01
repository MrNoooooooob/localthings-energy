# Security and privacy

This project consumes energy data from already-authorized LocalThings sessions. It does not collect SmartThings account credentials or retrieve pairing secrets. The existing upstream integration remains responsible for authorization.

Do not post certificates, pre-shared keys, tokens, device IDs, IP/MAC addresses, backups, configuration files, complete logs or unredacted time-series in public issues or pull requests. Report vulnerabilities through GitHub private vulnerability reporting **once the owner has enabled it**. If it is unavailable, request a private contact channel without including any vulnerability details or credentials in a public issue.

The optional local CSV export and reference capture produce potentially sensitive household time-series; keep those files private. Reference capture uses a token entered locally and does not save it. Only deliberately anonymized aggregate metrics should be shared.

Experimental Push and Direct modes may affect SmartThings Energy. Prefer the passive Bridge whenever compatible upstream sensors exist. Do not operate competing subscriptions.
