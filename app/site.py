"""Local file encryption website with a separate Qiskit demo."""

from __future__ import annotations

import base64
import json
import os
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from Crypto.PublicKey import MLKEM
from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.utils import secure_filename

from app.crypto.poc import SealedFile, decrypt_bytes, encrypt_bytes, generate_recipient_key

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_REQUEST_BYTES = 32 * 1024 * 1024
FORMAT_VERSION = 1
ALGORITHM = "ML-KEM-768 + HPKE-export + HKDF-SHA256 + AES-256-GCM"


def _encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _decode(value: str) -> bytes:
    return base64.b64decode(value, validate=True)


def _get_key(key_path: Path, passphrase: str) -> MLKEM.MLKEMKey:
    key_path.parent.mkdir(parents=True, exist_ok=True)
    if key_path.exists():
        key = MLKEM.import_key(key_path.read_bytes(), passphrase=passphrase)
        if not key.has_private():
            raise ValueError("The stored key is not a private key.")
        return key
    key = generate_recipient_key()
    private_key_pem = key.export_key(format="PEM", passphrase=passphrase)
    key_path.write_bytes(private_key_pem.encode("ascii"))
    return key


def create_app() -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    instance = Path(__file__).resolve().parents[1] / "instance"
    (instance / "storage").mkdir(parents=True, exist_ok=True)

    passphrase = os.environ.get("PQE_KEY_PASSWORD", "")
    if len(passphrase) < 16:
        raise RuntimeError("Set PQE_KEY_PASSWORD to a private passphrase of at least 16 characters before starting Flask.")
    try:
        recipient_key = _get_key(instance / "keys" / "mlkem768-private.pem", passphrase)
    except (ValueError, OSError) as exc:
        raise RuntimeError("Could not unlock the local ML-KEM key. Check PQE_KEY_PASSWORD; keep the key file unchanged.") from exc

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/api/encrypt")
    def encrypt_file():
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            return jsonify(error="Choose a file to encrypt."), 400
        plaintext = upload.read(MAX_FILE_BYTES + 1)
        if len(plaintext) > MAX_FILE_BYTES:
            return jsonify(error="Files must be 20 MB or smaller."), 413

        filename = secure_filename(upload.filename) or "encrypted-file.bin"
        metadata = json.dumps(
            {"filename": filename, "created_utc": datetime.now(timezone.utc).isoformat(), "version": FORMAT_VERSION},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        sealed = encrypt_bytes(plaintext, recipient_key.public_key(), metadata)
        container = json.dumps(
            {"version": FORMAT_VERSION, "algorithm": ALGORITHM, "metadata": _encode(metadata),
             "enc": _encode(sealed.enc), "nonce": _encode(sealed.nonce),
             "ciphertext": _encode(sealed.ciphertext), "tag": _encode(sealed.tag)},
            separators=(",", ":"),
        ).encode("utf-8")

        (instance / "storage" / f"{uuid.uuid4().hex}.pqef").write_bytes(container)
        response = send_file(BytesIO(container), mimetype="application/octet-stream", as_attachment=True,
                             download_name=f"{filename}.pqef")
        response.headers["X-Download-Filename"] = f"{filename}.pqef"
        return response

    @app.post("/api/decrypt")
    def decrypt_file():
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            return jsonify(error="Choose a .pqef encrypted file."), 400
        try:
            document = json.loads(upload.read(MAX_REQUEST_BYTES + 1))
            if not isinstance(document, dict) or document.get("version") != FORMAT_VERSION or document.get("algorithm") != ALGORITHM:
                raise ValueError("Unsupported format.")
            metadata = _decode(document["metadata"])
            info = json.loads(metadata)
            if info.get("version") != FORMAT_VERSION or not isinstance(info.get("filename"), str):
                raise ValueError("Invalid metadata.")
            sealed = SealedFile(enc=_decode(document["enc"]), nonce=_decode(document["nonce"]),
                                ciphertext=_decode(document["ciphertext"]), tag=_decode(document["tag"]))
            plaintext = decrypt_bytes(sealed, recipient_key, metadata)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            return jsonify(error="Decryption failed. The file may be damaged or from a different project key."), 400

        filename = secure_filename(info["filename"]) or "decrypted-file.bin"
        response = send_file(BytesIO(plaintext), mimetype="application/octet-stream", as_attachment=True, download_name=filename)
        response.headers["X-Download-Filename"] = filename
        return response

    @app.post("/api/qiskit-demo")
    def qiskit_demo():
        """Run a Bell-state circuit for learning; it does not encrypt files."""
        try:
            from qiskit import QuantumCircuit
            from qiskit.primitives import StatevectorSampler
        except ImportError:
            return jsonify(error="Install Qiskit with pip install -r requirements.txt."), 503
        circuit = QuantumCircuit(2)
        circuit.h(0)
        circuit.cx(0, 1)
        circuit.measure_all()
        result = StatevectorSampler().run([circuit], shots=256).result()[0]
        return jsonify(circuit=str(circuit.draw(output="text")), counts=result.data.meas.get_counts(),
                       explanation="The two simulated qubits are entangled; measurements are expected mostly as 00 or 11. This demo is separate from file encryption.")

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error="Upload is too large. Choose a file no larger than 20 MB."), 413

    return app
