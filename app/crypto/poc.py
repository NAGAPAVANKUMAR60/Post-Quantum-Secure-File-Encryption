"""Small ML-KEM/HPKE + HKDF + AES-GCM proof of concept."""

from __future__ import annotations

from dataclasses import dataclass

from Crypto.Cipher import AES
from Crypto.Hash import SHA256
from Crypto.Protocol import HPKE
from Crypto.Protocol.KDF import HKDF
from Crypto.PublicKey import MLKEM
from Crypto.Random import get_random_bytes

INFO = b"pq-file-encryption-poc-v1"
HKDF_CONTEXT = b"pq-file-encryption/aes-256-gcm/v1"
NONCE_SIZE = 12
TAG_SIZE = 16


@dataclass(frozen=True)
class SealedFile:
    """Public envelope fields; deliberately contains no private key material."""

    enc: bytes
    nonce: bytes
    ciphertext: bytes
    tag: bytes


def generate_recipient_key() -> MLKEM.MLKEMKey:
    """Generate a local ML-KEM-768 recipient key pair."""

    return MLKEM.generate(param_set=MLKEM.ML_KEM_768)


def _derive_aes_key(hpke_context: HPKE.HPKE_Cipher) -> bytes:
    """Export HPKE secret material and derive an independent AES-256 key."""

    secret = hpke_context.export(HKDF_CONTEXT, 32)
    return HKDF(secret, 32, b"", SHA256, context=HKDF_CONTEXT)


def encrypt_bytes(plaintext: bytes, recipient_public_key: MLKEM.MLKEMKey, aad: bytes) -> SealedFile:
    """Encrypt bytes for a recipient and authenticate caller-supplied metadata."""

    if recipient_public_key.has_private():
        recipient_public_key = recipient_public_key.public_key()

    hpke = HPKE.new(receiver_key=recipient_public_key, aead_id=HPKE.AEAD.EXPORT_ONLY, info=INFO)
    key = _derive_aes_key(hpke)
    nonce = get_random_bytes(NONCE_SIZE)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_SIZE)
    cipher.update(aad)
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)
    return SealedFile(enc=hpke.enc, nonce=nonce, ciphertext=ciphertext, tag=tag)


def decrypt_bytes(envelope: SealedFile, recipient_private_key: MLKEM.MLKEMKey, aad: bytes) -> bytes:
    """Decrypt and authenticate an envelope; raises ValueError on tampering."""

    if not recipient_private_key.has_private():
        raise ValueError("A recipient private key is required")

    hpke = HPKE.new(
        receiver_key=recipient_private_key,
        aead_id=HPKE.AEAD.EXPORT_ONLY,
        enc=envelope.enc,
        info=INFO,
    )
    key = _derive_aes_key(hpke)
    cipher = AES.new(key, AES.MODE_GCM, nonce=envelope.nonce, mac_len=TAG_SIZE)
    cipher.update(aad)
    return cipher.decrypt_and_verify(envelope.ciphertext, envelope.tag)
