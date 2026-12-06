
"""Pembaca secret HashiCorp Vault KV v2."""
import logging
import os

log = logging.getLogger("vpti.vault")
_cache: dict | None = None


def _load() -> dict:
    global _cache

    if _cache is not None:
        return _cache

    env = os.getenv("ENV", "development")
    addr = os.getenv("VAULT_ADDR")

    if not addr:
        if env == "production":
            raise RuntimeError("Production wajib menggunakan VAULT_ADDR")
        _cache = {}
        return _cache

    try:
        import hvac

        client = hvac.Client(
            url=addr,
            token=os.getenv("VAULT_TOKEN") or None,
            timeout=5,
        )

        role_id = os.getenv("VAULT_ROLE_ID")
        secret_id = os.getenv("VAULT_SECRET_ID")

        if role_id and secret_id:
            result = client.auth.approle.login(
                role_id=role_id,
                secret_id=secret_id,
            )
            client.token = result["auth"]["client_token"]

        if not client.is_authenticated():
            raise RuntimeError("Autentikasi Vault gagal")

        response = client.secrets.kv.v2.read_secret_version(
            path=os.getenv("VAULT_SECRET_PATH", "vpti-ls"),
            mount_point=os.getenv("VAULT_MOUNT", "secret"),
            raise_on_deleted_version=True,
        )

        _cache = response["data"]["data"]
        log.info("Secret berhasil dimuat dari Vault")
        return _cache

    except Exception:
        log.exception("Gagal mengambil secret dari Vault")
        raise RuntimeError("Tidak dapat memuat secret dari Vault") from None


def get_secret(key: str, default: str = "") -> str:
    secrets = _load()
    value = secrets.get(key)

    if value is not None and str(value):
        return str(value)

    if os.getenv("ENV", "development") == "production":
        raise RuntimeError(f"Secret wajib tersedia di Vault: {key}")

    return os.getenv(key.upper(), default)

