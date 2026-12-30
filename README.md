# CipherShare

CipherShare is a local educational project for classifying, encrypting, and sharing documents. It includes a Streamlit frontend, AES-256-GCM file encryption, account sign-in, access controls, and an activity log.

## What you need

- Windows 10 or 11
- Python 3.11 or later, with the Python Launcher (`py`)
- Visual Studio Code (optional; the project also runs from PowerShell)
- Internet access the first time you install Python packages

## Run it in Visual Studio Code

1. Extract the ZIP to a regular folder, such as `Documents\CipherShare`.
2. In VS Code, choose **File â†’ Open Folder** and select the extracted `CipherShare` folder.
3. Choose **Terminal â†’ Run Task â†’ Setup CipherShare**. This creates `.venv` and installs the packages from `requirements.txt`.
4. Choose **Terminal â†’ Run Task â†’ Run CipherShare**.
5. Open the local URL shown in the terminal, usually `http://localhost:8501`.

The setup and run tasks use a one-process PowerShell execution-policy bypass for these project scripts; they do not change the computer-wide policy.

## Run it from PowerShell

From the extracted project folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

Open the local URL printed by Streamlit. If port 8501 is already in use, Streamlit may select another port and print that URL instead.

## First use

Create an account with a password of at least 12 characters, then sign in. Upload a PDF, TXT, or DOCX file, choose the minimum sensitivity level, and select **Classify and encrypt**. Use **My files** to search/filter files and prepare a decrypted download. Use **Sharing** to grant or revoke access for another registered user.

## Local data and encryption key

The app creates its database under `data/`, encrypted file blobs under `storage/encrypted_files/`, and a master key under `.secrets/` the first time it runs. The ZIP does not include a virtual environment, database, uploaded documents, encrypted files, logs, or master key.

Keep the `.secrets/master-key.hex` file safe and back it up together with the database and encrypted storage if you need to preserve files across machines. Losing the key means the encrypted files cannot be decrypted. Do not send the key with the ZIP or share it publicly.

## Project scope

The included classifier is a transparent keyword baseline, not a trained machine-learning model; its confidence values are illustrative. The local prototype temporarily handles plaintext during classification and download. It is intended for learning and demonstration, not production use.
## Deploy a public demo on Streamlit Community Cloud

1. Push this project to a GitHub repository. Keep `.streamlit/secrets.toml` and `.secrets/` out of GitHub.
2. In Streamlit Community Cloud, create an app from the repository, using `app.py` as the entrypoint.
3. Create your CipherShare account with a strong password before inviting other users.
4. In the app's **Secrets** settings, add `CIPHERSHARE_MASTER_KEY = "<64 hex characters>"` and `CIPHERSHARE_ADMIN_USERNAME = "<your exact CipherShare username>"`.
5. Sign in with that account. The **Admin** page shows account registrations, signup dates, successful sign-in totals, and recent sign-ins.
6. Deploy the app and share its `streamlit.app` URL.

The admin page is available only to the account whose username matches `CIPHERSHARE_ADMIN_USERNAME`. It does not display passwords or IP addresses. New registrations and successful sign-ins are recorded in the SQLite database.

The Community Cloud filesystem is not persistent. Accounts, the SQLite database, and encrypted uploads stored locally by this demo can disappear after a restart or redeploy. Do not use it for important or sensitive files.
