# From Kyber to ML-KEM: Hybrid Post-Quantum Key Exchange in TLS 1.3

Research paper and companion implementation for a Cryptology module assessment
(Gisma University of Applied Sciences, June 2026).

## Contents

| Path | Description |
|---|---|
| [`paper.md`](paper.md) | The research paper in Markdown (~3,100 words, Harvard referencing) |
| [`paper.docx`](paper.docx) | The same paper as the formatted Word submission document |
| [`implementation/`](implementation/) | Reproducible benchmark of ML-KEM (FIPS 203) vs RSA-2048 and X25519 |
| [`make_docx.py`](make_docx.py) | Build script that renders `paper.md` into `paper.docx` |

## Summary

The paper evaluates hybrid X25519+ML-KEM key exchange as the migration path for
TLS 1.3 in the post-quantum transition. It defines the research question
(hybrid versus pure post-quantum deployment), reviews four core papers spanning
the Kyber primitive, the quantum risk model, TLS benchmarking and
organisational migration, and contributes an original benchmark showing that
communication size — not computation — is the binding migration cost
(~2.2 kB extra per handshake for the deployed `X25519MLKEM768` group).

## Run the benchmark

```
pip install kyber-py cryptography
python implementation/benchmark_pqc.py 30
```

See [`implementation/README.md`](implementation/README.md) for methodology,
fairness notes and the measured results reported in the paper.
