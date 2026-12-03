"""Exportação completa da conta (R12): uma cópia de tudo o que é da pessoa, para backup ou migração."""

from sqlalchemy import Table, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.modules.auth.models import User

# Segredos e controles internos: nunca saem, nem para a própria pessoa.
EXCLUDED_TABLES = frozenset({"users", "user_sessions", "password_reset_tokens", "rate_limit_events"})
EXCLUDED_COLUMNS = frozenset({"password_hash", "token_hash"})
EXPORT_VERSION = 1


def _owner_filter(table: Table, user_id: int):
    """Filtro por dono. Tabelas de ligação (sem user_id) seguem a chave do lado que tem dono."""
    if "user_id" in table.c:
        return table.c.user_id == user_id
    for column in table.c:
        for fk in column.foreign_keys:
            parent = fk.column.table
            if "user_id" in parent.c:
                owned = select(fk.column).where(parent.c.user_id == user_id)
                return column.in_(owned)
    return None  # catálogo global (ex.: achievements): não pertence a ninguém


def _rows(db: Session, table: Table, user_id: int) -> list[dict]:
    condition = _owner_filter(table, user_id)
    columns = [c for c in table.c if c.name not in EXCLUDED_COLUMNS]
    order = [c for c in table.primary_key.columns]
    result = db.execute(select(*columns).where(condition).order_by(*order))
    return [dict(row._mapping) for row in result]


def export_account(db: Session, user: User) -> dict:
    tables = {}
    for table in Base.metadata.sorted_tables:
        if table.name in EXCLUDED_TABLES or _owner_filter(table, user.id) is None:
            continue
        tables[table.name] = _rows(db, table, user.id)
    profile = {c.name: getattr(user, c.key) for c in User.__table__.c if c.name not in EXCLUDED_COLUMNS}
    return {"version": EXPORT_VERSION, "user": profile, "tables": tables}
