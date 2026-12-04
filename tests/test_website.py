from io import BytesIO

from app.site import create_app


def test_website_encrypts_and_decrypts_upload(monkeypatch):
    monkeypatch.setenv("PQE_KEY_PASSWORD", "test-only-password-1234")
    client = create_app().test_client()

    encrypted = client.post(
        "/api/encrypt",
        data={"file": (BytesIO(b"my own local file"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert encrypted.status_code == 200
    assert encrypted.headers["X-Download-Filename"] == "notes.txt.pqef"
    assert b"my own local file" not in encrypted.data

    decrypted = client.post(
        "/api/decrypt",
        data={"file": (BytesIO(encrypted.data), "notes.txt.pqef")},
        content_type="multipart/form-data",
    )
    assert decrypted.status_code == 200
    assert decrypted.headers["X-Download-Filename"] == "notes.txt"
    assert decrypted.data == b"my own local file"


def test_website_rejects_modified_encrypted_file(monkeypatch):
    monkeypatch.setenv("PQE_KEY_PASSWORD", "test-only-password-1234")
    client = create_app().test_client()
    encrypted = client.post(
        "/api/encrypt",
        data={"file": (BytesIO(b"secret"), "secret.txt")},
        content_type="multipart/form-data",
    )
    changed = bytearray(encrypted.data)
    changed[-3] ^= 1

    decrypted = client.post(
        "/api/decrypt",
        data={"file": (BytesIO(changed), "changed.pqef")},
        content_type="multipart/form-data",
    )
    assert decrypted.status_code == 400


def test_qiskit_demo_is_a_separate_working_route(monkeypatch):
    monkeypatch.setenv("PQE_KEY_PASSWORD", "test-only-password-1234")
    response = create_app().test_client().post("/api/qiskit-demo")

    assert response.status_code == 200
    result = response.get_json()
    assert sum(result["counts"].values()) == 256
    assert set(result["counts"]).issubset({"00", "11"})
