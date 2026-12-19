# Media Integrity

**Comparação técnica local de mídias digitais | Local technical comparison of digital media**

MVP educacional, desenvolvido com auxílio de IA. Use apenas mídias sintéticas ou arquivos de teste autorizados. Não é um sistema pericial certificado.

## Português

O Media Integrity calcula SHA-256 e tamanho, compara arquivos digitais e, opcionalmente, coleta metadados técnicos de áudio/vídeo via `ffprobe`. O relatório JSON registra o escopo e as limitações. O objetivo é demonstrar Python, tratamento de arquivos, integração com utilitário local, automação de relatórios e raciocínio sobre integridade.

**Não autentica mídia:** hashes coincidentes indicam igualdade binária com alta confiança; hashes diferentes indicam bytes diferentes, e não necessariamente fraude ou manipulação ilícita. Metadados iguais não implicam conteúdo igual. A ferramenta não afirma autoria, procedência, autenticidade, ausência de edição ou validade jurídica.

### Executar

Requer Python 3.11+ e não usa bibliotecas externas obrigatórias. Instalar FFmpeg/ffprobe no PATH é opcional para extrair metadados locais.

```bash
python -m media_integrity demo demo_media
python -m media_integrity inspect demo_media/synthetic-original.wav --probe
python -m media_integrity compare demo_media/synthetic-original.wav demo_media/synthetic-copy.wav --probe
python -m media_integrity compare demo_media/synthetic-original.wav demo_media/synthetic-changed.wav --probe --output comparison.json
```

A demonstração gera três áudios WAV de 1 segundo, sem vozes ou dados pessoais: tom original, cópia binária e versão com uma amostra modificada. O segundo par tem tamanho e metadados técnicos iguais, mas SHA-256 diferente. O relatório não inclui caminhos absolutos; ainda contém nomes de arquivo, que podem identificar dados se usados com mídias reais.

Com `--probe`, o resultado registra status `ok`, `failed` ou `unavailable`; sem essa opção, `not_requested`. Falha de metadados não invalida o cálculo de hash, mas deve ser registrada e não é uma extração bem-sucedida. A exportação não sobrescreve arquivos existentes.

## English

Media Integrity is a local learning prototype that streams media bytes through SHA-256, compares file hashes and sizes, optionally extracts selected audio/video metadata using local ffprobe, and exports a JSON report. It uses no required network service or paid API.

Python 3.11+; install ffprobe only for optional technical metadata.

```bash
python -m media_integrity demo demo_media
python -m media_integrity compare demo_media/synthetic-original.wav demo_media/synthetic-changed.wav --probe --output comparison.json
python -m unittest discover -s tests -v
```

The generated 1-second waveform samples are fictional. A changed sample produces a different SHA-256, even if technical metadata and size remain unchanged. A hash comparison is **not** authenticity, authorship, source, legal admissibility or tamper-detection proof by itself.

## Architecture / Arquitetura

```mermaid
flowchart LR
  CLI[CLI] --> V[Local path and container checks]
  V --> S[Limited temporary snapshot]
  S --> H[Streaming SHA-256]
  S --> P[Optional ffprobe]
  H --> C[Compare hash and size]
  P --> C
  C --> R[JSON report with limitations]
```

- Accepted containers: WAV, MP4/M4A/MOV with ftyp header, WEBM/MKV with EBML header; basic signature checks, not universal media parsing.
- Maximum input: 100 MiB per file, regular local files only. URLs, UNC paths and symlinks are rejected.
- Temporary snapshot hashed incrementally, checked for casual source changes and removed at end. ffprobe operates on that snapshot with an explicit demuxer and file protocol, 10-second timeout, output-size check and metadata field allowlist.
- FFprobe output is best effort; no arbitrary embedded tags are exported.

See [SECURITY.md](SECURITY.md), [AI_USAGE.md](AI_USAGE.md), [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) and [TEST_RESULTS.md](TEST_RESULTS.md).

## Verification

```bash
python -m unittest discover -s tests -v
python -m compileall -q media_integrity
```

The local development run passed all 11 tests, including real ffprobe against generated synthetic WAVs. Optional ffprobe or symlink tests may skip on other environments. Remote CI was not run.

## Limitations and roadmap

- Not forensic acquisition software: no write blocker, chain of custody, signed manifest, independently verified timestamp or immutable audit.
- Checks for file modification do not prove absence of a hostile race; timestamps and metadata may be manipulated.
- The parser is not sandboxed; never use untrusted malicious media. A time limit and post-run output-size check are not comprehensive CPU, memory or disk isolation.
- Only limited technical metadata is collected; do not infer editing, source or timestamps. No deep codec verification, perceptual similarity, metadata authenticity tests, production security review or legal validation.
- Next: add fixtures across supported containers, independent verification of metadata, source-hash manifest/signing optional, explicit evidence handling procedures if separately scoped and assessed, more stringent OS-level parser isolation.

License: MIT.
