from __future__ import annotations

import hashlib
import json
import logging
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519

from .config import HarnessConfig
from .latex import booktabs_table
from .run import RunContext
from .stats import summarize_ns
from .workload import WorkloadMessage, iter_workload

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChannelSpec:
    condition: str
    security_level: str
    kem: str | None
    sig: str


@dataclass(frozen=True)
class HandshakeOutcome:
    key: bytes
    handshake_bytes: int
    auth_public_key_bytes: int


def channel_specs(config: HarnessConfig) -> list[ChannelSpec]:
    pairings = config.raw["mechanisms"]["pairings"]
    specs = []
    for condition in config.raw["secure_channel"]["conditions"]:
        for level in config.raw["secure_channel"]["security_levels"]:
            pairing = pairings[level]
            if condition == "classical":
                specs.append(ChannelSpec(condition, level, None, "Ed25519"))
            elif condition == "pqc":
                specs.append(ChannelSpec(condition, level, pairing["kem"], pairing["sig"]))
            elif condition == "hybrid":
                specs.append(ChannelSpec(condition, level, pairing.get("hybrid_kem", pairing["kem"]), pairing["sig"]))
            else:
                raise ValueError(f"Unsupported channel condition: {condition}")
    return specs


def run_secure_channel_benchmark(
    config: HarnessConfig,
    run_context: RunContext,
    handshake_iterations: int | None = None,
    handshake_warmup: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    iterations = int(handshake_iterations or config.raw["secure_channel"]["handshake_iterations"])
    warmup = int(handshake_warmup if handshake_warmup is not None else config.raw["secure_channel"]["handshake_warmup_iterations"])
    if iterations < 1000:
        raise ValueError("Phase 2 handshake timing requires N >= 1000 iterations.")

    workload_messages = list(iter_workload(config))
    specs = channel_specs(config)

    handshake_rows: list[dict[str, Any]] = []
    frame_rows: list[dict[str, Any]] = []
    frame_raw_rows: list[dict[str, Any]] = []

    for spec in specs:
        LOGGER.info("benchmarking handshake condition=%s level=%s", spec.condition, spec.security_level)
        handshake_samples, outcome = _time_handshake(spec, iterations, warmup)
        handshake_rows.append(
            {
                "condition": spec.condition,
                "security_level": spec.security_level,
                "kem": spec.kem or "",
                "sig": spec.sig,
                "handshake_bytes": outcome.handshake_bytes,
                "auth_public_key_bytes": outcome.auth_public_key_bytes,
                "unit": "ms",
                "statistic_type": "session_establishment_latency",
                "warmup_n": warmup,
                "clock": "time.perf_counter_ns",
                **summarize_ns(handshake_samples),
            }
        )

        LOGGER.info("benchmarking AEAD workload condition=%s level=%s", spec.condition, spec.security_level)
        frame_summary, raw_rows = _measure_workload_aead(config, spec, outcome.key, workload_messages)
        frame_rows.append(frame_summary)
        frame_raw_rows.extend(raw_rows)

    handshake_df = pd.DataFrame(handshake_rows)
    frame_df = pd.DataFrame(frame_rows)
    frame_raw_df = pd.DataFrame(frame_raw_rows)
    write_secure_channel_artifacts(config, run_context, handshake_df, frame_df, frame_raw_df)
    return handshake_df, frame_df


def _time_handshake(spec: ChannelSpec, iterations: int, warmup: int) -> tuple[list[int], HandshakeOutcome]:
    resource, operation = _make_handshake_operation(spec)
    samples: list[int] = []
    outcome: HandshakeOutcome | None = None
    try:
        for index in range(iterations + warmup):
            start = time.perf_counter_ns()
            current = operation()
            elapsed = time.perf_counter_ns() - start
            if index >= warmup:
                samples.append(elapsed)
                outcome = current
    finally:
        for item in resource:
            free = getattr(item, "free", None)
            if callable(free):
                free()
    if outcome is None:
        raise RuntimeError("Handshake benchmark produced no timed samples.")
    return samples, outcome


def _make_handshake_operation(spec: ChannelSpec) -> tuple[list[Any], Callable[[], HandshakeOutcome]]:
    if spec.condition == "classical":
        signer = ed25519.Ed25519PrivateKey.generate()
        verifier = signer.public_key()
        auth_public_key_bytes = len(_ed25519_public_bytes(verifier))

        def run() -> HandshakeOutcome:
            client_private = x25519.X25519PrivateKey.generate()
            server_private = x25519.X25519PrivateKey.generate()
            client_public = client_private.public_key()
            server_public = server_private.public_key()
            client_shared = client_private.exchange(server_public)
            server_shared = server_private.exchange(client_public)
            if client_shared != server_shared:
                raise RuntimeError("X25519 shared secret mismatch.")
            transcript = _x25519_public_bytes(client_public) + _x25519_public_bytes(server_public)
            signature = signer.sign(transcript)
            verifier.verify(signature, transcript)
            return HandshakeOutcome(
                key=_derive_key(client_shared),
                handshake_bytes=len(transcript) + len(signature),
                auth_public_key_bytes=auth_public_key_bytes,
            )

        return [], run

    import oqs

    signer = oqs.Signature(spec.sig)
    sig_public = signer.generate_keypair()
    auth_public_key_bytes = len(sig_public)

    def pqc_components() -> tuple[bytes, bytes, bytes]:
        with oqs.KeyEncapsulation(spec.kem) as kem:
            public_key = kem.generate_keypair()
            ciphertext, client_shared = kem.encap_secret(public_key)
            server_shared = kem.decap_secret(ciphertext)
        if client_shared != server_shared:
            raise RuntimeError(f"{spec.kem} shared secret mismatch.")
        return public_key, ciphertext, client_shared

    if spec.condition == "pqc":

        def run() -> HandshakeOutcome:
            public_key, ciphertext, shared_secret = pqc_components()
            transcript = public_key + ciphertext
            signature = signer.sign(transcript)
            if not signer.verify(transcript, signature, sig_public):
                raise RuntimeError(f"{spec.sig} verification failed.")
            return HandshakeOutcome(
                key=_derive_key(shared_secret),
                handshake_bytes=len(transcript) + len(signature),
                auth_public_key_bytes=auth_public_key_bytes,
            )

        return [signer], run

    if spec.condition == "hybrid":

        def run() -> HandshakeOutcome:
            client_private = x25519.X25519PrivateKey.generate()
            server_private = x25519.X25519PrivateKey.generate()
            client_public = client_private.public_key()
            server_public = server_private.public_key()
            x_client_shared = client_private.exchange(server_public)
            x_server_shared = server_private.exchange(client_public)
            if x_client_shared != x_server_shared:
                raise RuntimeError("Hybrid X25519 shared secret mismatch.")
            kem_public, kem_ciphertext, kem_shared = pqc_components()
            x_transcript = _x25519_public_bytes(client_public) + _x25519_public_bytes(server_public)
            transcript = x_transcript + kem_public + kem_ciphertext
            signature = signer.sign(transcript)
            if not signer.verify(transcript, signature, sig_public):
                raise RuntimeError(f"{spec.sig} verification failed.")
            return HandshakeOutcome(
                key=_derive_key(x_client_shared + kem_shared),
                handshake_bytes=len(transcript) + len(signature),
                auth_public_key_bytes=auth_public_key_bytes,
            )

        return [signer], run

    raise ValueError(f"Unsupported channel condition: {spec.condition}")


def _measure_workload_aead(
    config: HarnessConfig,
    spec: ChannelSpec,
    key: bytes,
    messages: list[WorkloadMessage],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    aead_config = config.raw["secure_channel"]["aead"]
    nonce_bytes = int(aead_config["nonce_bytes"])
    tag_bytes = int(aead_config["tag_bytes"])
    per_message_signing = bool(config.raw["secure_channel"].get("per_message_signing", False))
    signer, auth_public_key, signature_bytes = _message_signer(spec) if per_message_signing else (None, None, 0)
    aead = AESGCM(key)

    encrypt_samples: list[int] = []
    decrypt_samples: list[int] = []
    total_samples: list[int] = []
    class_counts: dict[str, int] = defaultdict(int)
    class_payload_bytes: dict[str, int] = defaultdict(int)
    raw_rows: list[dict[str, Any]] = []
    total_payload_bytes = 0
    total_transmitted_bytes = 0

    for index, message in enumerate(messages):
        nonce = index.to_bytes(nonce_bytes, "little", signed=False)
        associated_data = message.message_class.encode("utf-8")
        start_total = time.perf_counter_ns()
        start_encrypt = time.perf_counter_ns()
        ciphertext = aead.encrypt(nonce, message.payload, associated_data)
        encrypt_ns = time.perf_counter_ns() - start_encrypt
        signature = b""
        if signer is not None:
            signature = _sign_message(signer, ciphertext)
            _verify_message(spec, signer, auth_public_key, ciphertext, signature)
        start_decrypt = time.perf_counter_ns()
        plaintext = aead.decrypt(nonce, ciphertext, associated_data)
        decrypt_ns = time.perf_counter_ns() - start_decrypt
        total_ns = time.perf_counter_ns() - start_total
        if plaintext != message.payload:
            raise RuntimeError("AEAD round-trip plaintext mismatch.")

        payload_bytes = len(message.payload)
        transmitted_bytes = len(nonce) + len(ciphertext) + len(signature)
        overhead_bytes = transmitted_bytes - payload_bytes
        total_payload_bytes += payload_bytes
        total_transmitted_bytes += transmitted_bytes
        class_counts[message.message_class] += 1
        class_payload_bytes[message.message_class] += payload_bytes
        encrypt_samples.append(encrypt_ns)
        decrypt_samples.append(decrypt_ns)
        total_samples.append(total_ns)
        raw_rows.append(
            {
                "condition": spec.condition,
                "security_level": spec.security_level,
                "message_index": index,
                "message_class": message.message_class,
                "scheduled_time_s": message.scheduled_time_s,
                "payload_bytes": payload_bytes,
                "transmitted_bytes": transmitted_bytes,
                "overhead_bytes": overhead_bytes,
                "encrypt_ns": encrypt_ns,
                "decrypt_ns": decrypt_ns,
                "total_ns": total_ns,
            }
        )

    summary = {
        "condition": spec.condition,
        "security_level": spec.security_level,
        "kem": spec.kem or "",
        "sig": spec.sig,
        "aead": aead_config["algorithm"],
        "per_message_signing": per_message_signing,
        "message_count": len(messages),
        "payload_bytes": total_payload_bytes,
        "transmitted_bytes": total_transmitted_bytes,
        "total_overhead_bytes": total_transmitted_bytes - total_payload_bytes,
        "overhead_bytes_per_message": (total_transmitted_bytes - total_payload_bytes) / len(messages),
        "nonce_bytes": nonce_bytes,
        "tag_bytes": tag_bytes,
        "signature_bytes_per_message": signature_bytes,
        "unit": "ms",
        "statistic_type": "per_message_aead_roundtrip_latency",
        "clock": "time.perf_counter_ns",
    }
    for prefix, samples in (
        ("encrypt", encrypt_samples),
        ("decrypt", decrypt_samples),
        ("roundtrip", total_samples),
    ):
        stats = summarize_ns(samples)
        for key_name, value in stats.items():
            summary[f"{prefix}_{key_name}"] = value

    for message_class in sorted(class_counts):
        summary[f"{message_class}_count"] = class_counts[message_class]
        summary[f"{message_class}_payload_bytes"] = class_payload_bytes[message_class]

    return summary, raw_rows


def _message_signer(spec: ChannelSpec):
    if spec.condition == "classical":
        signer = ed25519.Ed25519PrivateKey.generate()
        return signer, signer.public_key(), 64

    import oqs

    signer = oqs.Signature(spec.sig)
    public_key = signer.generate_keypair()
    return signer, public_key, int(signer.details["length_signature"])


def _sign_message(signer: Any, ciphertext: bytes) -> bytes:
    if isinstance(signer, ed25519.Ed25519PrivateKey):
        return signer.sign(ciphertext)
    return signer.sign(ciphertext)


def _verify_message(spec: ChannelSpec, signer: Any, public_key: Any, ciphertext: bytes, signature: bytes) -> None:
    if spec.condition == "classical":
        public_key.verify(signature, ciphertext)
        return
    if not signer.verify(ciphertext, signature, public_key):
        raise RuntimeError(f"{spec.sig} per-message signature verification failed.")


def write_secure_channel_artifacts(
    config: HarnessConfig,
    run_context: RunContext,
    handshake_df: pd.DataFrame,
    frame_df: pd.DataFrame,
    frame_raw_df: pd.DataFrame,
) -> None:
    config.paper_dir.mkdir(parents=True, exist_ok=True)
    run_context.run_dir.mkdir(parents=True, exist_ok=True)

    _write_df(handshake_df, config.paper_dir / "handshake_costs.csv", run_context.run_dir / "handshake_costs.csv")
    _write_df(frame_df, config.paper_dir / "per_frame_crypto_costs.csv", run_context.run_dir / "per_frame_crypto_costs.csv")
    _write_df(
        frame_raw_df,
        config.paper_dir / "per_frame_crypto_raw_samples.csv",
        run_context.run_dir / "per_frame_crypto_raw_samples.csv",
    )

    (config.paper_dir / "handshake_costs.tex").write_text(_handshake_latex(handshake_df), encoding="utf-8")
    (config.paper_dir / "per_frame_crypto_costs.tex").write_text(_frame_latex(frame_df), encoding="utf-8")
    (run_context.run_dir / "handshake_costs.tex").write_text(_handshake_latex(handshake_df), encoding="utf-8")
    (run_context.run_dir / "per_frame_crypto_costs.tex").write_text(_frame_latex(frame_df), encoding="utf-8")

    _append_phase2_results(config.paper_dir / "RESULTS.md", handshake_df, frame_df)
    manifest = {
        "run_id": run_context.run_id,
        "handshake_costs_csv": str(config.paper_dir / "handshake_costs.csv"),
        "per_frame_crypto_costs_csv": str(config.paper_dir / "per_frame_crypto_costs.csv"),
        "per_frame_crypto_raw_samples_csv": str(config.paper_dir / "per_frame_crypto_raw_samples.csv"),
    }
    (run_context.run_dir / "secure_channel_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _write_df(df: pd.DataFrame, *targets: Path) -> None:
    for target in targets:
        df.to_csv(target, index=False)


def _handshake_latex(df: pd.DataFrame) -> str:
    rows = []
    for _, row in df.sort_values(["condition", "security_level"]).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                row["kem"] or "-",
                row["sig"],
                int(row["n"]),
                f"{row['p50_ms']:.6f}",
                f"{row['p95_ms']:.6f}",
                f"{row['p99_ms']:.6f}",
                int(row["handshake_bytes"]),
            ]
        )
    return booktabs_table(
        ["Condition", "Level", "KEM", "Sig", "N", "p50 ms", "p95 ms", "p99 ms", "Handshake B"],
        rows,
    )


def _frame_latex(df: pd.DataFrame) -> str:
    rows = []
    for _, row in df.sort_values(["condition", "security_level"]).iterrows():
        rows.append(
            [
                row["condition"],
                row["security_level"],
                int(row["message_count"]),
                f"{row['roundtrip_p50_ms']:.6f}",
                f"{row['roundtrip_p95_ms']:.6f}",
                f"{row['roundtrip_p99_ms']:.6f}",
                f"{row['overhead_bytes_per_message']:.2f}",
            ]
        )
    return booktabs_table(
        ["Condition", "Level", "Messages", "p50 ms", "p95 ms", "p99 ms", "Overhead B/msg"],
        rows,
    )


def _append_phase2_results(results_path: Path, handshake_df: pd.DataFrame, frame_df: pd.DataFrame) -> None:
    existing = results_path.read_text(encoding="utf-8") if results_path.exists() else "# Results\n"
    existing = existing.split("\n## Phase 2 Secure Channel", 1)[0].rstrip()
    lines = [
        existing,
        "",
        "## Phase 2 Secure Channel",
        "",
        "Phase 2 composes session-establishment and AEAD data-protection paths over the Phase 2a synthetic workload. These values remain cryptographic/channel-processing costs only; they are not physical headset motion-to-photon measurements.",
        "",
    ]
    for _, row in handshake_df.sort_values(["condition", "security_level"]).iterrows():
        lines.append(
            f"- {row['condition']} {row['security_level']} handshake: p50={row['p50_ms']:.6f} ms, "
            f"p95={row['p95_ms']:.6f} ms, p99={row['p99_ms']:.6f} ms "
            f"(N={int(row['n'])}, handshake bytes={int(row['handshake_bytes'])})."
        )
    lines.append("")
    for _, row in frame_df.sort_values(["condition", "security_level"]).iterrows():
        lines.append(
            f"- {row['condition']} {row['security_level']} AEAD over workload: round-trip p50={row['roundtrip_p50_ms']:.6f} ms, "
            f"p95={row['roundtrip_p95_ms']:.6f} ms, p99={row['roundtrip_p99_ms']:.6f} ms "
            f"(N={int(row['roundtrip_n'])} messages, overhead={row['overhead_bytes_per_message']:.2f} B/message)."
        )
    lines.append("")
    results_path.write_text("\n".join(lines), encoding="utf-8")


def _derive_key(secret: bytes) -> bytes:
    return hashlib.sha256(secret).digest()


def _x25519_public_bytes(public_key: x25519.X25519PublicKey) -> bytes:
    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def _ed25519_public_bytes(public_key: ed25519.Ed25519PublicKey) -> bytes:
    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
