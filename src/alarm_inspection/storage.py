"""Small persistence boundary for inspection intake."""

from __future__ import annotations

import os
import logging
import tempfile
import time
import json
from uuid import uuid4
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, Date, DateTime, String, Text, create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from alarm_inspection.domain.inspection_names import build_inspection_name, location_from_address


class Base(DeclarativeBase):
    pass


class PointListPreview(Base):
    __tablename__ = 'point_list_previews'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    category: Mapped[str] = mapped_column(String(40))
    sha256: Mapped[str] = mapped_column(String(64))
    rows_json: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    custom_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    store_number: Mapped[str] = mapped_column(String(100))
    store_type: Mapped[str] = mapped_column(String(80), default="Walmart - Supercenter")
    address: Mapped[str] = mapped_column(String(500))
    city: Mapped[str] = mapped_column(String(120), default="")
    state: Mapped[str] = mapped_column(String(2), default="")
    zip_code: Mapped[str] = mapped_column(String(10), default="", server_default="")
    manager_name: Mapped[str] = mapped_column(String(120), default="")
    store_phone_number: Mapped[str] = mapped_column(String(80), default="")
    inspector_name: Mapped[str] = mapped_column(String(120), default="")
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="received")
    workflow_status: Mapped[str] = mapped_column(String(40), default="Ready", server_default="Ready")
    panels_json: Mapped[str] = mapped_column(Text, default="[]", server_default="[]")
    reasons_json: Mapped[str] = mapped_column(Text, default="[]", server_default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    @property
    def name(self) -> str:
        return self.custom_name or build_inspection_name(self.store_number, self.city or "", self.state or "", self.start_date or self.created_at.date())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    username_key: Mapped[str | None] = mapped_column(String(1024), nullable=True, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(600))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    force_password_reset: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("FALSE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    session_token: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[str] = mapped_column(String(1000), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PointList(Base):
    __tablename__ = "point_lists"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    category: Mapped[str] = mapped_column(String(40))
    filename: Mapped[str] = mapped_column(String(255))
    path: Mapped[str] = mapped_column(String(1000))
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class InspectionAuditEntry(Base):
    __tablename__ = "inspection_audit_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    point_list_id: Mapped[str] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(80))
    details_json: Mapped[str] = mapped_column(Text)
    decided_by: Mapped[str] = mapped_column(String(36))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PanelType(Base):
    __tablename__ = "panel_types"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    name_key: Mapped[str] = mapped_column(String(120), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InspectionTask(Base):
    __tablename__ = "inspection_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    text: Mapped[str] = mapped_column(String(200))
    text_key: Mapped[str] = mapped_column(String(600), unique=True)
    input_type: Mapped[str] = mapped_column(String(20), default="checkbox")
    options_json: Mapped[str] = mapped_column(Text, default="[]")
    section: Mapped[str] = mapped_column(String(20), default="compliance", server_default="compliance", nullable=False)
    default_value: Mapped[str] = mapped_column(String(2000), default="", server_default="", nullable=False)
    position: Mapped[int] = mapped_column(default=1)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InspectionChecklistDecision(Base):
    __tablename__ = "inspection_checklist_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    task_id: Mapped[str] = mapped_column(String(36), index=True)
    nfpa_form_id: Mapped[str] = mapped_column(String(36), default="", server_default="", nullable=False)
    task_text: Mapped[str] = mapped_column(String(200))
    input_type: Mapped[str] = mapped_column(String(20), default="checkbox")
    value: Mapped[str] = mapped_column(String(2000), default="")
    options_json: Mapped[str] = mapped_column(Text, default="[]")
    completed: Mapped[bool] = mapped_column(Boolean)
    decided_by: Mapped[str] = mapped_column(String(36))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class NfpaForm(Base):
    __tablename__ = "nfpa_forms"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(40), default="")
    is_original: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class NfpaFormDecisionLink(Base):
    __tablename__ = "nfpa_form_decision_links"
    decision_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    form_id: Mapped[str] = mapped_column(String(36), index=True)


class FieldHelp(Base):
    __tablename__ = "field_help"
    field_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    body: Mapped[str] = mapped_column(Text, default="")
    media_json: Mapped[str] = mapped_column(Text, default="[]")
    revision: Mapped[int] = mapped_column(default=0)
    updated_by: Mapped[str] = mapped_column(String(36))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class HelpMedia(Base):
    __tablename__ = "help_media"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    field_id: Mapped[str] = mapped_column(String(120), index=True)
    content_type: Mapped[str] = mapped_column(String(80))
    filename: Mapped[str] = mapped_column(String(255))


class SourceFile(Base):
    __tablename__ = "source_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    path: Mapped[str] = mapped_column(String(1000))
    kind: Mapped[str] = mapped_column(String(40))


class PointListDecision(Base):
    __tablename__ = "point_list_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    point_list_id: Mapped[str] = mapped_column(String(36), index=True)
    address: Mapped[int | None] = mapped_column(nullable=True)
    text: Mapped[str] = mapped_column(String(500))
    location: Mapped[str] = mapped_column(String(500), default="")
    device_highlighted: Mapped[bool] = mapped_column(Boolean, default=False)
    device_event_missing: Mapped[bool] = mapped_column(Boolean, default=False)
    accepted: Mapped[bool] = mapped_column(default=True)
    deleted: Mapped[bool] = mapped_column(default=False)
    reason: Mapped[str] = mapped_column(String(200), default="technician review")


class PointListEventDate(Base):
    __tablename__ = "point_list_event_dates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String(36), index=True)
    point_list_id: Mapped[str] = mapped_column(String(36), index=True)
    point_address: Mapped[int] = mapped_column(index=True)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_filename: Mapped[str] = mapped_column(String(255), default="")


class PointListPendingEventDate(Base):
    __tablename__ = "point_list_pending_event_dates"

    inspection_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    point_list_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    point_address: Mapped[int] = mapped_column(primary_key=True)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_filename: Mapped[str] = mapped_column(String(255), default="")


class InspectionPdfDraft(Base):
    __tablename__ = "inspection_pdf_drafts"

    inspection_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    fields_json: Mapped[str] = mapped_column(String(20000), default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InspectionPdfTemplateDraft(Base):
    __tablename__ = "inspection_pdf_template_drafts"

    inspection_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    template_key: Mapped[str] = mapped_column(String(80), primary_key=True)
    fields_json: Mapped[str] = mapped_column(String(50000), default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def open_store():
    url = os.getenv("DATABASE_URL")
    if not url:
        default_db = Path(tempfile.gettempdir()) / "alarm-inspection.db"
        default_db.parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{default_db.as_posix()}"

    last_error: Exception | None = None
    for attempt in range(1, 6):
        try:
            engine = create_engine(url, pool_pre_ping=True)
            Base.metadata.create_all(engine)
            _ensure_user_columns(engine)
            _ensure_inspection_columns(engine)
            _ensure_point_list_decision_columns(engine)
            _ensure_checklist_columns(engine)
            _ensure_point_list_columns(engine)
            # Optional integration metadata is isolated from existing tables and
            # imports. A failure here must not disable current inspection work.
            from alarm_inspection.integrations.pdf_feature import enabled
            pdf_available = False
            if enabled():
                try:
                    from alarm_inspection.integrations.pdf_schema import initialize_pdf_store
                    initialize_pdf_store(engine)
                    pdf_available = True
                except Exception:
                    logging.getLogger(__name__).error('PDF integrations unavailable; existing inspection workflows remain enabled.')
            return sessionmaker(bind=engine, expire_on_commit=False,
                                info={'pdf_integrations_available': pdf_available})
        except SQLAlchemyError as exc:  # pragma: no cover - depends on external DB readiness
            last_error = exc
            if attempt == 5 or url.startswith("sqlite"):
                raise
            time.sleep(2)

    if last_error is not None:
        raise last_error
    raise RuntimeError("Unable to initialize the inspection database store.")


def _ensure_inspection_columns(engine) -> None:
    existing_columns = {
        column["name"]
        for column in inspect(engine).get_columns("inspections")
    }
    statements: list[str] = []
    if "panels_json" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN panels_json TEXT NOT NULL DEFAULT '[]'")
    if "reasons_json" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN reasons_json TEXT NOT NULL DEFAULT '[]'")
    if "workflow_status" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN workflow_status VARCHAR(40) NOT NULL DEFAULT 'Ready'")
    elif engine.dialect.name == "postgresql":
        column = next(c for c in inspect(engine).get_columns("inspections") if c["name"] == "workflow_status")
        if "Open" in str(column.get("default")):
            statements.append("ALTER TABLE inspections ALTER COLUMN workflow_status SET DEFAULT 'Ready'")
    if "custom_name" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN custom_name VARCHAR(200)")
    if "zip_code" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN zip_code VARCHAR(10) NOT NULL DEFAULT ''")
    for column in inspect(engine).get_columns("inspections"):
        name = column["name"]
        if name not in ("start_date", "completion_date") or column["nullable"]:
            continue
        if engine.dialect.name == "postgresql":
            statements.append(f"ALTER TABLE inspections ALTER COLUMN {name} DROP NOT NULL")
        elif engine.dialect.name == "sqlite":
            # SQLite needs a nullable copy of the legacy required column.
            statements.extend([
                f"ALTER TABLE inspections ADD COLUMN {name}_optional DATE",
                f"UPDATE inspections SET {name}_optional = {name}",
                f"ALTER TABLE inspections DROP COLUMN {name}",
                f"ALTER TABLE inspections RENAME COLUMN {name}_optional TO {name}",
            ])
    if "due_date" not in existing_columns:
        statements.append("ALTER TABLE inspections ADD COLUMN due_date DATE")
    if "store_type" not in existing_columns:
        statements.append(
            "ALTER TABLE inspections ADD COLUMN store_type VARCHAR(80) DEFAULT 'Walmart - Supercenter'"
        )
    if "inspector_name" not in existing_columns:
        statements.append(
            "ALTER TABLE inspections ADD COLUMN inspector_name VARCHAR(120) DEFAULT ''"
        )
    for column, length in (("city", 120), ("state", 2), ("manager_name", 120), ("store_phone_number", 80)):
        if column not in existing_columns:
            statements.append(f"ALTER TABLE inspections ADD COLUMN {column} VARCHAR({length}) DEFAULT ''")
    with engine.begin() as connection:
        if statements and engine.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        for statement in statements:
            connection.execute(text(statement))
        migrated_ids = connection.execute(text(
            "UPDATE inspections SET workflow_status = 'Ready' WHERE workflow_status = 'Open' RETURNING id"
        )).scalars().all()
        if migrated_ids:
            connection.execute(InspectionAuditEntry.__table__.insert(), [
                {"id": str(uuid4()), "inspection_id": ident, "point_list_id": "",
                 "action": "inspection_status_migrated", "decided_by": "system:status-options",
                 "decided_at": datetime.now(timezone.utc),
                 "details_json": json.dumps({"before": "Open", "after": "Ready", "reason": "Open option retired"})}
                for ident in migrated_ids
            ])
        rows = connection.execute(text(
            "SELECT id, address, city, state FROM inspections WHERE city = '' OR state = '' OR city IS NULL OR state IS NULL"
        )).mappings().all()
        for row in rows:
            city, state = location_from_address(row["address"] or "")
            connection.execute(text("UPDATE inspections SET city = :city, state = :state WHERE id = :id"),
                               {"id": row["id"], "city": row["city"] or city, "state": row["state"] or state})


def _ensure_point_list_decision_columns(engine) -> None:
    existing_columns = {
        column["name"]
        for column in inspect(engine).get_columns("point_list_decisions")
    }
    statements: list[str] = []
    if "location" not in existing_columns:
        statements.append(
            "ALTER TABLE point_list_decisions ADD COLUMN location VARCHAR(500) DEFAULT ''"
        )
    if "device_highlighted" not in existing_columns:
        statements.append(
            "ALTER TABLE point_list_decisions ADD COLUMN device_highlighted BOOLEAN DEFAULT FALSE"
        )
    if "device_event_missing" not in existing_columns:
        statements.append(
            "ALTER TABLE point_list_decisions ADD COLUMN device_event_missing BOOLEAN DEFAULT FALSE"
        )
    if not statements:
        return
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def _ensure_checklist_columns(engine) -> None:
    additions = {
        "inspection_tasks": {"section": "VARCHAR(20) NOT NULL DEFAULT 'compliance'", "input_type": "VARCHAR(20) DEFAULT 'checkbox'", "options_json": "TEXT DEFAULT '[]'", "default_value": "VARCHAR(2000) NOT NULL DEFAULT ''"},
        "inspection_checklist_decisions": {"nfpa_form_id": "VARCHAR(36) NOT NULL DEFAULT ''", "input_type": "VARCHAR(20) DEFAULT 'checkbox'", "value": "VARCHAR(2000) DEFAULT ''", "options_json": "TEXT DEFAULT '[]'"},
    }
    for table, columns in additions.items():
        existing = {column["name"] for column in inspect(engine).get_columns(table)}
        with engine.begin() as connection:
            if engine.dialect.name == 'sqlite' and table == 'inspection_tasks' and 'section' not in existing:
                # SQLite needs an explicit BEGIN to make column creation and
                # the one-time field move atomic together.
                connection.exec_driver_sql('BEGIN IMMEDIATE')
            for name, definition in columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}"))
                    if table == "inspection_tasks" and name == "section":
                        # One-time move only. IDs, answers, types and options stay intact.
                        connection.execute(text("UPDATE inspection_tasks SET section = 'nfpa72' "
                            "WHERE lower(trim(text)) IN ('panel model', 'firmware version')"))


def _ensure_point_list_columns(engine) -> None:
    existing = {column["name"] for column in inspect(engine).get_columns("point_lists")}
    with engine.begin() as connection:
        for name, definition in (("deleted_at", "TIMESTAMP WITH TIME ZONE" if engine.dialect.name == "postgresql" else "DATETIME"),
                                 ("deleted_by", "VARCHAR(36)")):
            if name not in existing:
                connection.execute(text(f"ALTER TABLE point_lists ADD COLUMN {name} {definition}"))


def _ensure_user_columns(engine) -> None:
    """Add login IDs without changing stable user IDs, passwords, or sessions."""
    columns = {column["name"] for column in inspect(engine).get_columns("users")}
    with engine.begin() as connection:
        if "is_archived" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN is_archived BOOLEAN NOT NULL DEFAULT FALSE"))
        for name, length in (("username", 255), ("username_key", 1024)):
            if name not in columns:
                connection.execute(text(f"ALTER TABLE users ADD COLUMN {name} VARCHAR({length})"))
        for row in connection.execute(text("SELECT id, email, username FROM users WHERE username_key IS NULL")).mappings().all():
            username = row["username"] or row["email"]
            connection.execute(text("UPDATE users SET username=:username, username_key=:key WHERE id=:id"),
                               {"username": username, "key": username.strip().casefold(), "id": row["id"]})
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username_key ON users (username_key)"))
