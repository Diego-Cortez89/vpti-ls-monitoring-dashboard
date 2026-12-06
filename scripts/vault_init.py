"""Isi secret aplikasi ke Vault (KV v2). Jalan di Windows PowerShell maupun WSL2.

Pakai:
  $env:VAULT_ADDR="http://127.0.0.1:8200"; $env:VAULT_TOKEN="<token>"   # PowerShell
  python scripts/vault_init.py

Password tidak ditampilkan saat diketik dan tidak disimpan di file apa pun.
Kosongkan password untuk membuat otomatis (ditampilkan satu kali di akhir).
"""
import getpass
import os
import secrets
import sys

import hvac

ROLES = ["admin", "supervisor", "verifikator", "viewer"]
MOUNT = os.getenv("VAULT_MOUNT", "secret")
PATH = os.getenv("VAULT_SECRET_PATH", "vpti-ls")

client = hvac.Client(url=os.getenv("VAULT_ADDR", "http://127.0.0.1:8200"),
                     token=os.getenv("VAULT_TOKEN") or getpass.getpass("Vault token: "))
if not client.is_authenticated():
    sys.exit("Gagal autentikasi ke Vault.")

try:
    client.secrets.kv.v2.read_secret_version(path=PATH, mount_point=MOUNT)
    if input(f"{MOUNT}/{PATH} sudah ada. Timpa semua nilai? (ketik 'ya'): ").strip().lower() != "ya":
        sys.exit("Dibatalkan.")
except hvac.exceptions.InvalidPath:
    pass

data = {"jwt_secret": secrets.token_hex(32)}
generated = {}
for role in ROLES:
    user = ""
    while not user:
        user = input(f"Username untuk {role}: ").strip()
    pwd = getpass.getpass(f"Password untuk {role} (kosong = buat otomatis): ")
    if not pwd:
        pwd = secrets.token_urlsafe(14)
        generated[user] = pwd
    elif len(pwd) < 8:
        sys.exit("Password minimal 8 karakter.")
    data[f"{role}_username"], data[f"{role}_password"] = user, pwd

client.secrets.kv.v2.create_or_update_secret(path=PATH, secret=data, mount_point=MOUNT)
print(f"\nSecret tersimpan di Vault: {MOUNT}/{PATH}")
if generated:
    print("Password otomatis (catat sekarang, tidak akan ditampilkan lagi):")
    for u, p in generated.items():
        print(f"  {u}: {p}")
