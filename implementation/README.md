# Empirical Benchmark — ML-KEM vs Classical Key Establishment

Companion implementation for the research report *"Hybrid Post-Quantum Key
Exchange: Evaluating the Migration to ML-KEM in Transport Layer Security"*.

## What it does

`benchmark_pqc.py` measures, on three axes, the cost of replacing classical
key establishment with the NIST-standardized ML-KEM (FIPS 203):

1. **Communication cost** — public-key and ciphertext sizes (exact, fixed by
   the FIPS 203 / RFC 7748 specifications, so implementation-independent).
2. **Computation cost** — median wall-clock time over 30 runs for key
   generation, encapsulation/encryption and decapsulation/decryption.
3. **Hybrid overhead** — derived wire overhead of the `X25519MLKEM768`
   hybrid TLS 1.3 group versus classical X25519.

Schemes compared: X25519 (ECDH), RSA-2048 (OAEP key transport),
ML-KEM-512/768/1024.

## Fairness note (design decision)

ML-KEM runs on `kyber-py`, a pure-Python *reference* implementation, while
RSA/X25519 go through OpenSSL's optimised C via `pyca/cryptography`. ML-KEM
timings are therefore pessimistic upper bounds and are interpreted as such
in the report; the size measurements — the figures that drive the
protocol-level analysis — are exact. Optimised C implementations (liboqs,
BoringSSL) execute ML-KEM-768 encapsulation in tens of microseconds.

## Reproduce

```
pip install kyber-py cryptography
python benchmark_pqc.py 30
```

Results reported in the paper were obtained with Python 3.11.1 on Windows 11
(x86-64 consumer laptop), kyber-py 1.2.0, cryptography 46.0.7.

## Results (this machine)

```
Scheme                            PK (B)  CT (B)  SS (B)  keygen ms  encaps ms  decaps ms
-----------------------------------------------------------------------------------------
X25519 (ECDH)                         32      32      32      0.037      0.036      0.046
RSA-2048 (OAEP key transport)        270     256      32     29.411      0.027      0.281
ML-KEM-512  (NIST level 1)           800     768      32      2.097      3.100      4.448
ML-KEM-768  (NIST level 3)          1184    1088      32      3.773      5.019      7.104
ML-KEM-1024 (NIST level 5)          1568    1568      32      6.589      8.008     12.982

Hybrid X25519MLKEM768 TLS 1.3 key-share sizes: client 1216 B, server 1120 B
(vs 32 B + 32 B classical X25519: +2272 B per handshake)
```
