# Security and limitations

Use generated or trusted authorized test files only. There is no upload service or remote connection. No real client, personal, legal or judicial media should be committed.

| Threat | Mitigation | Residual risk |
|---|---|---|
| Remote URL or special local input | Reject URLs/UNC paths, initial symlink and regular-file checks, explicit bounded reads | Network-mounted filesystems and hostile path races are not comprehensively detected |
| Huge files | Limit 100 MiB per input, stream in 1 MiB chunks | Temporary disk space is required; no hard filesystem quota |
| FFprobe format/parser attacks | Explicit limited demuxer and allowed file protocol, local file snapshot, no shell, 10s timeout | Parser is not isolated; possible resource spikes or local references; no untrusted media |
| ffprobe output size | Restrict output to selected technical fields; post-run byte-size and stream-count checks | Temporary output is written before size check; no hard disk quota |
| Report overwrite | Exclusive create, JSON extension only | Choose a trusted local destination |
| Data disclosure | No network, no absolute input paths, arbitrary media tags omitted, temporary snapshot cleanup | File basename and selected metadata remain; abrupt crash can leave temporary material |
| Mistaken integrity interpretation | Report explicit limits, compare hash + size separately from metadata | No provenance, authenticity, authorship, absence-of-editing or legal guarantees |

The source should be protected from modification separately; changed file stat during sampling is a detected operational error, not a forensic chain of custody. Keep FFmpeg current through your operating system and use a trusted installation. Do not expose this CLI as a file-processing web service without parser isolation, authentication, input screening and legal/security reviews.
