# Local test record

Python 3.12.16; ffprobe 7.1.6 available locally.

- `python -m unittest discover -s tests -v`: **11 tests passed, zero skipped, zero failures** (observed 0.464 s for entire suite).
- `python -m compileall -q media_integrity`: exit code 0.

Tests cover independent SHA-256 comparison, identical and altered WAVs, same-size changed content, real ffprobe metadata, missing/time-limited helper, invalid paths/types/signatures, symlink rejection, file size limit, no-overwrite report/demo behavior and CLI integration. Tests generate all media locally. This timing is not a throughput benchmark. No production readiness, security review, other container decoding accuracy, Windows execution or remote CI run is claimed.
