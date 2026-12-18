from __future__ import annotations

from datetime import datetime, timezone
import os
from typing import TYPE_CHECKING, Any
from uuid import uuid4

if TYPE_CHECKING:
    from fastapi import Request

from alarm_inspection.api.security import DEFAULT_PASSWORD_FALLBACK, DEFAULT_PASSWORD_SETTING_KEY, password_record, verify_password
from alarm_inspection.storage import AppSetting, User, UserSession


def serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username or user.email,
        "is_active": bool(user.is_active),
        "status": "Active" if user.is_active else ("Archive" if user.is_archived else "Suspended"),
        "is_admin": bool(user.is_admin),
        "force_password_reset": bool(user.force_password_reset),
    }


def get_default_password(session) -> str:
    setting = session.get(AppSetting, DEFAULT_PASSWORD_SETTING_KEY)
    if setting is None or not setting.value:
        return DEFAULT_PASSWORD_FALLBACK
    return setting.value


def set_default_password(session, value: str) -> str:
    clean_value = value.strip() or DEFAULT_PASSWORD_FALLBACK
    setting = session.get(AppSetting, DEFAULT_PASSWORD_SETTING_KEY)
    now = datetime.now(timezone.utc)
    if setting is None:
        setting = AppSetting(
            key=DEFAULT_PASSWORD_SETTING_KEY,
            value=clean_value,
            updated_at=now,
        )
        session.add(setting)
    else:
        setting.value = clean_value
        setting.updated_at = now
    return clean_value


def get_force_password_reset_default(session) -> bool:
    from alarm_inspection.api.security import (
        FORCE_PASSWORD_RESET_DEFAULT_FALLBACK,
        FORCE_PASSWORD_RESET_DEFAULT_SETTING_KEY,
    )

    setting = session.get(AppSetting, FORCE_PASSWORD_RESET_DEFAULT_SETTING_KEY)
    if setting is None or setting.value is None:
        return FORCE_PASSWORD_RESET_DEFAULT_FALLBACK
    return str(setting.value).strip().lower() in {"1", "true", "yes", "on"}


def set_force_password_reset_default(session, value: bool) -> bool:
    from alarm_inspection.api.security import FORCE_PASSWORD_RESET_DEFAULT_SETTING_KEY

    clean_value = bool(value)
    stored_value = "1" if clean_value else "0"
    setting = session.get(AppSetting, FORCE_PASSWORD_RESET_DEFAULT_SETTING_KEY)
    now = datetime.now(timezone.utc)
    if setting is None:
        setting = AppSetting(
            key=FORCE_PASSWORD_RESET_DEFAULT_SETTING_KEY,
            value=stored_value,
            updated_at=now,
        )
        session.add(setting)
    else:
        setting.value = stored_value
        setting.updated_at = now
    return clean_value


def seed_initial_admin(store) -> None:
    admin_email = "john.porter@securitybuildingcontrols.com"
    with store.begin() as session:
        default_password = get_default_password(session)
        set_default_password(session, default_password)
        set_force_password_reset_default(session, get_force_password_reset_default(session))
        existing = session.query(User).filter(User.email == admin_email).first()
        if existing is not None:
            # A required reset may intentionally use the administrator-configured default.
            # Preserve that reset; retire only a legacy credential usable without a reset.
            if not existing.force_password_reset and verify_password(DEFAULT_PASSWORD_FALLBACK, existing.password_hash):
                existing.password_hash = password_record(_bootstrap_password())
                existing.force_password_reset = True
                session.query(UserSession).filter_by(user_id=existing.id).delete(synchronize_session=False)
            return
        if session.query(User).filter(User.is_admin.is_(True)).first() is not None:
            return
        session.add(
            User(
                id=str(uuid4()),
                email=admin_email,
                username=admin_email,
                username_key=admin_email.casefold(),
                password_hash=password_record(_bootstrap_password()),
                is_admin=True,
                force_password_reset=True,
                is_active=True,
                created_at=datetime.now(timezone.utc),
            )
        )


def _bootstrap_password() -> str:
    password = os.getenv("INSPECTIONS_BOOTSTRAP_ADMIN_PASSWORD", "")
    if len(password) < 12 or password == DEFAULT_PASSWORD_FALLBACK:
        raise RuntimeError("Set INSPECTIONS_BOOTSTRAP_ADMIN_PASSWORD to a unique secret of at least 12 characters before initializing the administrator.")
    return password


def get_user_from_request(store, request: "Request", session_cookie: str) -> User | None:
    token = request.cookies.get(session_cookie)
    if not token:
        return None
    now = datetime.now(timezone.utc)
    with store() as session:
        session_row = (
            session.query(UserSession)
            .filter(UserSession.session_token == token, UserSession.expires_at >= now)
            .first()
        )
        if session_row is None:
            return None
        user = session.get(User, session_row.user_id)
        if user is None or not user.is_active:
            return None
        return user


def phone_browser(request: "Request") -> bool:
    # Browser-reported device hints supplement the role check, not device attestation.
    agent = request.headers.get("user-agent", "").lower()
    return (
        request.headers.get("sec-ch-ua-mobile") == "?1"
        or any(marker in agent for marker in ("iphone", "ipod", "windows phone"))
        or ("android" in agent and "mobile" in agent)
    )


def session_user(request: "Request", user: User) -> dict[str, Any]:
    return {**serialize_user(user), "admin_available": bool(user.is_admin) and not phone_browser(request)}


def require_admin(request: "Request") -> User:
    user = getattr(request.state, "current_user", None)
    if user is None or not bool(user.is_admin):
        raise PermissionError("Admin privileges are required.")
    if phone_browser(request):
        raise PermissionError("Administration is unavailable on phones.")
    return user
