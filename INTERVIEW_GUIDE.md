# Learning and interview guide / Guia de estudo

Relevant roles: technical support/infrastructure, junior Python automation, digital evidence tooling, forensics support.

## Explain these points without AI

1. Why SHA-256? Deterministic cryptographic digest of bytes; a one-sample file change should produce a different digest. Matching hash and length provide strong evidence of byte equality, not provenance.
2. Why incremental reads? The file is processed in chunks, making hashing memory-efficient. A size cap limits input costs.
3. Why a temporary snapshot? Hashing and ffprobe inspect the same captured bytes, reducing inconsistent results due to ordinary source changes. The tool is not a forensic write blocker or immutable acquisition system.
4. Why metadata equality isn't content equality? The synthetic altered WAV keeps sample rate, duration and number of channels while one sample and the resulting hash change.
5. Why an optional ffprobe call instead of custom codec parsing? Reuse a mature tool with bounded inputs and allowlisted metadata fields. The subprocess still needs proper sandboxing before handling malicious files.
6. Why no path in reports and no arbitrary tags? Reduce unnecessary disclosure; file basenames and technical fields still need review.
7. What should production validation add? Parser isolation, controlled evidence handling, independently verified source acquisition and hashes, documented uncertainty, review and authorization.

## Exercises

- Run demo and compare the identical pair, then the changed pair. Explain actual hash and metadata outcomes separately.
- Calculate a hash independently with the OS tool (e.g. Get-FileHash -Algorithm SHA256 on Windows), compare with JSON.
- Test rejection of a TXT renamed as WAV, and ensure the original sample files remain unchanged.
- Remove ffprobe from PATH in a test environment and confirm that hash still works with metadata status unavailable.
- Add another synthetic format fixture (e.g. a locally generated MP4) and assert expected metadata; do not use customer or personal files.

## Résumé phrase after reproducing and understanding

PT: Protótipo assistido por IA para comparação técnica de mídias digitais, hashing SHA-256 incremental, integração local com ffprobe e exportação JSON, com limites de interpretação documentados.

EN: AI-assisted prototype for local digital media comparison, incremental SHA-256 hashing, ffprobe metadata integration and JSON reporting, with explicit interpretation limits.
