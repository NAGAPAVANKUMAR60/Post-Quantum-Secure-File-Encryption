from dataclasses import replace

import pytest

from app.crypto.poc import decrypt_bytes, encrypt_bytes, generate_recipient_key


def test_mlkem_hpke_hkdf_aes_gcm_round_trip():
    recipient = generate_recipient_key()
    message = b"Beginner-friendly post-quantum encryption proof"
    metadata = b'{"name":"notes.txt","format":1}'

    sealed = encrypt_bytes(message, recipient.public_key(), metadata)

    assert len(sealed.enc) == 1088  # ML-KEM-768 encapsulation ciphertext
    assert decrypt_bytes(sealed, recipient, metadata) == message


def test_modified_ciphertext_is_rejected():
    recipient = generate_recipient_key()
    sealed = encrypt_bytes(b"secret", recipient.public_key(), b"metadata")
    changed = replace(sealed, ciphertext=sealed.ciphertext[:-1] + bytes([sealed.ciphertext[-1] ^ 1]))

    with pytest.raises(ValueError):
        decrypt_bytes(changed, recipient, b"metadata")


def test_modified_metadata_is_rejected():
    recipient = generate_recipient_key()
    sealed = encrypt_bytes(b"secret", recipient.public_key(), b"original metadata")

    with pytest.raises(ValueError):
        decrypt_bytes(sealed, recipient, b"changed metadata")
