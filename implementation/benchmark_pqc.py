"""
Empirical benchmark: NIST ML-KEM (FIPS 203) vs classical key establishment.

Compares ML-KEM-512 / ML-KEM-768 / ML-KEM-1024 (pure-Python reference
implementation, kyber-py) against RSA-2048 key transport and X25519
ECDH (OpenSSL-backed, pyca/cryptography) on three axes:

  1. Communication cost  - public key / ciphertext sizes in bytes
                           (implementation-independent: fixed by the spec)
  2. Computation cost    - median wall-clock time for key generation,
                           encapsulation/encryption, decapsulation/decryption
  3. Shared secret size  - bytes of keying material established

Note on fairness: kyber-py is an unoptimised pure-Python reference, while
RSA/X25519 timings go through OpenSSL's optimised C. Absolute ML-KEM
timings are therefore pessimistic upper bounds; the *sizes* are exact and
are the figures used for protocol-level analysis in the report. Optimised
C implementations of ML-KEM (e.g. liboqs, BoringSSL) run encapsulation in
tens of microseconds - faster than RSA-2048 encryption.

Usage:  python benchmark_pqc.py [iterations]   (default 30)
"""

import statistics
import sys
import time

from kyber_py.ml_kem import ML_KEM_512, ML_KEM_768, ML_KEM_1024
from cryptography.hazmat.primitives.asymmetric import rsa, padding, x25519
from cryptography.hazmat.primitives import hashes

ITERS = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def med_ms(fn, iters=ITERS):
    """Median wall-clock milliseconds over `iters` runs."""
    samples = []
    for _ in range(iters):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000)
    return statistics.median(samples)


def bench_ml_kem(name, scheme):
    ek, dk = scheme.keygen()
    secret, ct = scheme.encaps(ek)
    assert scheme.decaps(dk, ct) == secret, "round-trip failed"
    return {
        "scheme": name,
        "pk_bytes": len(ek),
        "ct_bytes": len(ct),
        "ss_bytes": len(secret),
        "keygen_ms": med_ms(scheme.keygen),
        "encaps_ms": med_ms(lambda: scheme.encaps(ek)),
        "decaps_ms": med_ms(lambda: scheme.decaps(dk, ct)),
    }


def bench_rsa2048():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub = key.public_key()
    oaep = padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None,
    )
    secret = b"\x00" * 32
    ct = pub.encrypt(secret, oaep)
    assert key.decrypt(ct, oaep) == secret
    return {
        "scheme": "RSA-2048 (OAEP key transport)",
        "pk_bytes": 270,  # DER-encoded SubjectPublicKeyInfo, typical
        "ct_bytes": len(ct),
        "ss_bytes": 32,
        "keygen_ms": med_ms(
            lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048),
            iters=max(5, ITERS // 6),  # RSA keygen is slow; fewer samples
        ),
        "encaps_ms": med_ms(lambda: pub.encrypt(secret, oaep)),
        "decaps_ms": med_ms(lambda: key.decrypt(ct, oaep)),
    }


def bench_x25519():
    priv_a = x25519.X25519PrivateKey.generate()
    priv_b = x25519.X25519PrivateKey.generate()
    pub_b = priv_b.public_key()
    assert priv_a.exchange(pub_b) == priv_b.exchange(priv_a.public_key())
    return {
        "scheme": "X25519 (ECDH)",
        "pk_bytes": 32,
        "ct_bytes": 32,  # responder's public key plays the ciphertext role
        "ss_bytes": 32,
        "keygen_ms": med_ms(x25519.X25519PrivateKey.generate),
        "encaps_ms": med_ms(lambda: priv_b.exchange(priv_a.public_key())),
        "decaps_ms": med_ms(lambda: priv_a.exchange(pub_b)),
    }


def main():
    rows = [
        bench_x25519(),
        bench_rsa2048(),
        bench_ml_kem("ML-KEM-512  (NIST level 1)", ML_KEM_512),
        bench_ml_kem("ML-KEM-768  (NIST level 3)", ML_KEM_768),
        bench_ml_kem("ML-KEM-1024 (NIST level 5)", ML_KEM_1024),
    ]

    hdr = (
        f"{'Scheme':<32} {'PK (B)':>7} {'CT (B)':>7} {'SS (B)':>7} "
        f"{'keygen ms':>10} {'encaps ms':>10} {'decaps ms':>10}"
    )
    print(f"\nMedian of {ITERS} runs (RSA keygen: fewer), Python "
          f"{sys.version.split()[0]}, win32\n")
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(
            f"{r['scheme']:<32} {r['pk_bytes']:>7} {r['ct_bytes']:>7} "
            f"{r['ss_bytes']:>7} {r['keygen_ms']:>10.3f} "
            f"{r['encaps_ms']:>10.3f} {r['decaps_ms']:>10.3f}"
        )

    # Hybrid X25519MLKEM768 wire overhead vs classical X25519, as deployed
    # in TLS 1.3 (client share = ML-KEM pk + X25519 pk; server share =
    # ML-KEM ct + X25519 pk).
    mlkem768 = next(r for r in rows if "768" in r["scheme"])
    client_hybrid = mlkem768["pk_bytes"] + 32
    server_hybrid = mlkem768["ct_bytes"] + 32
    print(
        f"\nHybrid X25519MLKEM768 TLS 1.3 key-share sizes: "
        f"client {client_hybrid} B, server {server_hybrid} B "
        f"(vs 32 B + 32 B classical X25519: "
        f"+{client_hybrid + server_hybrid - 64} B per handshake)"
    )


if __name__ == "__main__":
    main()
