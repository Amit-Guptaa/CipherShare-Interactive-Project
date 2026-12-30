import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.keywrap import aes_key_wrap,aes_key_unwrap

def master_key():
    raw=os.environ.get("CIPHERSHARE_MASTER_KEY")
    if not raw:
        try:
            import streamlit as st
            raw=st.secrets.get("CIPHERSHARE_MASTER_KEY")
        except Exception:
            raw=None
    if not raw: raise RuntimeError("CIPHERSHARE_MASTER_KEY is not set. Set it as an environment variable or Streamlit secret.")
    try: key=bytes.fromhex(raw)
    except ValueError as exc: raise RuntimeError("Master key must be 64 hex characters.") from exc
    if len(key)!=32: raise RuntimeError("Master key must decode to 32 bytes.")
    return key

def encrypt(plaintext,aad):
    dek=AESGCM.generate_key(bit_length=256); nonce=os.urandom(12)
    return nonce,aes_key_wrap(master_key(),dek),AESGCM(dek).encrypt(nonce,plaintext,aad)

def decrypt(nonce,wrapped_dek,ciphertext,aad):
    dek=aes_key_unwrap(master_key(),wrapped_dek)
    return AESGCM(dek).decrypt(nonce,ciphertext,aad)
