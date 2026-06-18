from __future__ import annotations

from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric import ed25519, x25519


BENCH_MESSAGE = b"PQC XR healthcare benchmark message v1"


@dataclass(frozen=True)
class PrimitiveSpec:
    family: str
    primitive: str
    variant: str
    operation: str
    nist_level: int | None
    public_key_bytes: int | None = None
    secret_key_bytes: int | None = None
    ciphertext_bytes: int | None = None
    signature_bytes: int | None = None
    shared_secret_bytes: int | None = None


def pqc_kem_specs(mechanisms: list[str]) -> list[PrimitiveSpec]:
    import oqs

    specs: list[PrimitiveSpec] = []
    for mechanism in mechanisms:
        with oqs.KeyEncapsulation(mechanism) as kem:
            details = kem.details
            base = {
                "family": "pqc",
                "primitive": "kem",
                "variant": mechanism,
                "nist_level": int(details["claimed_nist_level"]),
                "public_key_bytes": int(details["length_public_key"]),
                "secret_key_bytes": int(details["length_secret_key"]),
                "ciphertext_bytes": int(details["length_ciphertext"]),
                "shared_secret_bytes": int(details["length_shared_secret"]),
            }
        for operation in ("keygen", "encaps", "decaps"):
            specs.append(PrimitiveSpec(operation=operation, **base))
    return specs


def pqc_sig_specs(mechanisms: list[str]) -> list[PrimitiveSpec]:
    import oqs

    specs: list[PrimitiveSpec] = []
    for mechanism in mechanisms:
        with oqs.Signature(mechanism) as sig:
            details = sig.details
            base = {
                "family": "pqc",
                "primitive": "signature",
                "variant": mechanism,
                "nist_level": int(details["claimed_nist_level"]),
                "public_key_bytes": int(details["length_public_key"]),
                "secret_key_bytes": int(details["length_secret_key"]),
                "signature_bytes": int(details["length_signature"]),
            }
        for operation in ("keygen", "sign", "verify"):
            specs.append(PrimitiveSpec(operation=operation, **base))
    return specs


def classical_specs() -> list[PrimitiveSpec]:
    return [
        PrimitiveSpec(
            family="classical",
            primitive="key_exchange",
            variant="X25519",
            operation="keygen",
            nist_level=None,
            public_key_bytes=32,
            secret_key_bytes=32,
            shared_secret_bytes=32,
        ),
        PrimitiveSpec(
            family="classical",
            primitive="key_exchange",
            variant="X25519",
            operation="exchange",
            nist_level=None,
            public_key_bytes=32,
            secret_key_bytes=32,
            shared_secret_bytes=32,
        ),
        PrimitiveSpec(
            family="classical",
            primitive="signature",
            variant="Ed25519",
            operation="keygen",
            nist_level=None,
            public_key_bytes=32,
            secret_key_bytes=32,
            signature_bytes=64,
        ),
        PrimitiveSpec(
            family="classical",
            primitive="signature",
            variant="Ed25519",
            operation="sign",
            nist_level=None,
            public_key_bytes=32,
            secret_key_bytes=32,
            signature_bytes=64,
        ),
        PrimitiveSpec(
            family="classical",
            primitive="signature",
            variant="Ed25519",
            operation="verify",
            nist_level=None,
            public_key_bytes=32,
            secret_key_bytes=32,
            signature_bytes=64,
        ),
    ]


def make_operation(spec: PrimitiveSpec):
    if spec.family == "pqc" and spec.primitive == "kem":
        return _make_pqc_kem_operation(spec.variant, spec.operation)
    if spec.family == "pqc" and spec.primitive == "signature":
        return _make_pqc_sig_operation(spec.variant, spec.operation)
    if spec.family == "classical" and spec.variant == "X25519":
        return _make_x25519_operation(spec.operation)
    if spec.family == "classical" and spec.variant == "Ed25519":
        return _make_ed25519_operation(spec.operation)
    raise ValueError(f"Unsupported primitive spec: {spec}")


def _make_pqc_kem_operation(mechanism: str, operation: str):
    import oqs

    if operation == "keygen":
        kem = oqs.KeyEncapsulation(mechanism)

        def run() -> None:
            kem.generate_keypair()

        return kem, run

    kem = oqs.KeyEncapsulation(mechanism)
    public_key = kem.generate_keypair()
    ciphertext, _ = kem.encap_secret(public_key)

    if operation == "encaps":

        def run() -> None:
            kem.encap_secret(public_key)

        return kem, run

    if operation == "decaps":

        def run() -> None:
            kem.decap_secret(ciphertext)

        return kem, run

    raise ValueError(f"Unsupported KEM operation: {operation}")


def _make_pqc_sig_operation(mechanism: str, operation: str):
    import oqs

    if operation == "keygen":
        sig = oqs.Signature(mechanism)

        def run() -> None:
            sig.generate_keypair()

        return sig, run

    sig = oqs.Signature(mechanism)
    public_key = sig.generate_keypair()
    signature = sig.sign(BENCH_MESSAGE)

    if operation == "sign":

        def run() -> None:
            sig.sign(BENCH_MESSAGE)

        return sig, run

    if operation == "verify":

        def run() -> None:
            ok = sig.verify(BENCH_MESSAGE, signature, public_key)
            if not ok:
                raise RuntimeError(f"{mechanism} verification failed during benchmark.")

        return sig, run

    raise ValueError(f"Unsupported signature operation: {operation}")


def _make_x25519_operation(operation: str):
    if operation == "keygen":

        def run() -> None:
            private_key = x25519.X25519PrivateKey.generate()
            private_key.public_key()

        return None, run

    if operation == "exchange":
        private_key = x25519.X25519PrivateKey.generate()
        peer_public_key = x25519.X25519PrivateKey.generate().public_key()

        def run() -> None:
            private_key.exchange(peer_public_key)

        return None, run

    raise ValueError(f"Unsupported X25519 operation: {operation}")


def _make_ed25519_operation(operation: str):
    if operation == "keygen":

        def run() -> None:
            private_key = ed25519.Ed25519PrivateKey.generate()
            private_key.public_key()

        return None, run

    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    signature = private_key.sign(BENCH_MESSAGE)

    if operation == "sign":

        def run() -> None:
            private_key.sign(BENCH_MESSAGE)

        return None, run

    if operation == "verify":

        def run() -> None:
            public_key.verify(signature, BENCH_MESSAGE)

        return None, run

    raise ValueError(f"Unsupported Ed25519 operation: {operation}")

