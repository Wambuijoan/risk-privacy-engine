import hashlib
import os

from dbt.adapters.duckdb.plugins import BasePlugin


def _pii_sha256(value: str | None) -> str | None:
    if value is None:
        return None

    salt = os.environ.get("PII_SALT", "")
    if len(salt) < 16:
        raise ValueError("PII_SALT is missing or shorter than 16 characters")

    return hashlib.sha256((salt + "|" + str(value)).encode("utf-8")).hexdigest()


class Plugin(BasePlugin):
    def configure_connection(self, conn):
        conn.create_function("pii_sha256", _pii_sha256, ["VARCHAR"], "VARCHAR")