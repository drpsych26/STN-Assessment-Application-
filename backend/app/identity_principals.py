"""Canonical Entra principal registry for the optional tid/oid identity mode.

The application subject is entra:<tid>:<oid>. Provider pairwise sub values are retained
separately and may rotate across app registrations without changing the STN principal.
No email matching or automatic legacy-account relinking is performed.
"""
from __future__ import annotations

import uuid

from . import audit, db


def record(application_subject: str, tenant_id: str, object_id: str, issuer: str, token_sub: str) -> None:
    """Record first sighting and append any provider-subject change in one transaction."""
    stamp = audit.now()
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO identity_principals "
            "(application_subject, tenant_id, object_id, issuer, token_sub, first_seen_at, last_seen_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(application_subject) DO NOTHING",
            (application_subject, tenant_id, object_id, issuer, token_sub, stamp, stamp),
        )
        row = conn.execute(
            "SELECT tenant_id, object_id, token_sub FROM identity_principals WHERE application_subject = ?",
            (application_subject,),
        ).fetchone()
        if row is None or row["tenant_id"] != tenant_id or row["object_id"] != object_id:
            raise db.StoreNotConfigured("Canonical identity principal registry is inconsistent.")
        if row["token_sub"] != token_sub:
            conn.execute(
                "INSERT INTO identity_principal_events "
                "(id, application_subject, issuer, previous_token_sub, new_token_sub, changed_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), application_subject, issuer, row["token_sub"], token_sub, stamp),
            )
            conn.execute(
                "UPDATE identity_principals SET issuer = ?, token_sub = ?, last_seen_at = ?, token_sub_changed_at = ? "
                "WHERE application_subject = ?",
                (issuer, token_sub, stamp, stamp, application_subject),
            )
            audit.append(conn, application_subject, "identity.token_subject_changed", "identity_principal",
                         application_subject, "ok")
        else:
            conn.execute(
                "UPDATE identity_principals SET issuer = ?, last_seen_at = ? WHERE application_subject = ?",
                (issuer, stamp, application_subject),
            )
