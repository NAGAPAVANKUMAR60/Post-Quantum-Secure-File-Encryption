# Post-Quantum File Vault

A local, beginner-friendly Flask website for encrypting and decrypting your own files. The cryptographic flow uses ML-KEM-768 through PyCryptodome HPKE, HKDF-SHA256, and AES-256-GCM. Qiskit powers a separate Bell-state learning demo; it is not involved in file encryption.

## Windows CMD: install and run

Open Command Prompt and move into this folder:

```cmd
cd /d "C:\Users\DELL\OneDrive\Desktop\Post-Quantum-File-Encryption"
```

Create the Python environment. The `py` launcher may not work on this computer, so use the installed interpreter path shown here:

```cmd
"C:\Users\DELL\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Set a private passphrase of at least 16 characters for the local ML-KEM key. Choose your own value and keep it safe:

```cmd
set "PQE_KEY_PASSWORD=ChooseYourOwnLongPrivatePassphrase"
```

Start the website on this computer only:

```cmd
python -m flask --app app.site:create_app run --debug --host 127.0.0.1
```

Open `http://127.0.0.1:5000` in your browser. Press **Ctrl+C** in Command Prompt to stop the server. Each time you open a new Command Prompt, activate `.venv`, set `PQE_KEY_PASSWORD` again, then run the server command.

## Using the website

1. On **Protect a file**, choose a file up to 20 MB and click **Encrypt and download**. The browser downloads a `.pqef` encrypted file. The same encrypted container is saved in `instance\storage`.
2. Keep the `.pqef` file. To restore it later, start the website with the same project key, choose the file in **Restore a file**, then click **Decrypt and download**. The server authenticates the metadata and encrypted contents before returning the original file.
3. **See a quantum circuit** runs a separate local Qiskit simulation. It demonstrates an entangled two-qubit state and does not process file data.

## Key and data handling

- The ML-KEM private key is created automatically on first launch and saved as a passphrase-protected file at `instance\keys\mlkem768-private.pem`.
- The key file and its passphrase are both needed to decrypt. Back them up securely. If either is lost, files encrypted for that key cannot be recovered.
- Private keys are never included in API responses. Plaintext is held briefly in server memory during a request; decrypted output is sent directly to your browser and is not saved by this app.
- The server binds to `127.0.0.1`, so it is intended for use on the same computer. Do not expose Flask's development server to the internet or a public network.
- Use only non-sensitive test files until the whole application has received an independent security review. This is an educational prototype, not audited security software.

## Project structure

```text
app/crypto/poc.py       ML-KEM/HPKE, HKDF and AES-GCM functions
app/site.py             Flask app and upload/encrypt/decrypt endpoints
templates/index.html    Website interface
static/css/style.css    Page styling
static/js/app.js        Upload/download interactions and Qiskit demo call
instance/keys/          Password-protected local private key
instance/storage/       Encrypted file copies
tests/                  Crypto proof-of-concept tests
requirements.txt        Pinned package versions
```

Run the crypto checks with:

```cmd
python -m pytest -q
```
