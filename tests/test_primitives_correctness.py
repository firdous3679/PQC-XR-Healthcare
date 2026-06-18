from __future__ import annotations

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519

from pqcxr_harness.primitives import BENCH_MESSAGE


@pytest.mark.parametrize("mechanism", ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"])
def test_pqc_kem_shared_secret_matches(mechanism: str) -> None:
    import oqs

    with oqs.KeyEncapsulation(mechanism) as kem:
        public_key = kem.generate_keypair()
        ciphertext, encapsulated_secret = kem.encap_secret(public_key)
        decapsulated_secret = kem.decap_secret(ciphertext)

    assert encapsulated_secret == decapsulated_secret
    assert len(encapsulated_secret) == 32


@pytest.mark.parametrize("mechanism", ["ML-DSA-44", "ML-DSA-65", "ML-DSA-87"])
def test_pqc_signature_verify_and_tamper_fail(mechanism: str) -> None:
    import oqs

    with oqs.Signature(mechanism) as sig:
        public_key = sig.generate_keypair()
        signature = sig.sign(BENCH_MESSAGE)

        assert sig.verify(BENCH_MESSAGE, signature, public_key)
        assert not sig.verify(BENCH_MESSAGE + b"tamper", signature, public_key)


def test_x25519_shared_secret_matches() -> None:
    alice_private = x25519.X25519PrivateKey.generate()
    bob_private = x25519.X25519PrivateKey.generate()

    alice_secret = alice_private.exchange(bob_private.public_key())
    bob_secret = bob_private.exchange(alice_private.public_key())

    assert alice_secret == bob_secret
    assert len(alice_secret) == 32


def test_ed25519_verify_and_tamper_fail() -> None:
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    signature = private_key.sign(BENCH_MESSAGE)

    public_key.verify(signature, BENCH_MESSAGE)
    with pytest.raises(InvalidSignature):
        public_key.verify(signature, BENCH_MESSAGE + b"tamper")

