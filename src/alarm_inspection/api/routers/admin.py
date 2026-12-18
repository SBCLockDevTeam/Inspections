from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse, Response

from alarm_inspection.api.auth_support import (
    get_default_password,
    get_force_password_reset_default,
    require_admin,
    serialize_user,
    set_default_password,
    set_force_password_reset_default,
)
from alarm_inspection.api.common import as_bool
from alarm_inspection.api.security import password_record
from alarm_inspection.storage import User, UserSession, PanelType
from alarm_inspection.api.panel_types import clean_panel_type_name
from sqlalchemy import or_, and_, func
from sqlalchemy.exc import IntegrityError
from alarm_inspection.domain.user_accounts import clean_user_id, clean_email


def create_router(store) -> APIRouter:
    router = APIRouter(prefix="/api/admin", tags=["admin"])

    @router.post("/panel-types")
    def admin_add_panel_type(request: Request, payload: dict = Body(default={})) -> Response:
        try:
            require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        try:
            value = payload.get("name")
            if not isinstance(value, str):
                raise ValueError("Panel type name is required.")
            name = clean_panel_type_name(value)
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        panel_type_id = str(uuid4())
        try:
            with store.begin() as session:
                session.add(PanelType(id=panel_type_id, name=name, name_key=name.casefold(),
                                      created_at=datetime.now(timezone.utc)))
        except IntegrityError:
            return JSONResponse(status_code=409, content={"error": "Panel type already exists."})
        return JSONResponse(status_code=201, content={
            "status": "created", "panel_type": {"id": panel_type_id, "name": name},
        })

    @router.get("/users")
    def admin_list_users(request: Request) -> Response:
        try:
            require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        with store() as session:
            users = session.query(User).order_by(User.email.asc()).all()
            return JSONResponse(content={"users": [serialize_user(user) for user in users]})

    @router.get("/settings")
    def admin_get_settings(request: Request) -> Response:
        try:
            require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        with store.begin() as session:
            default_password = get_default_password(session)
            set_default_password(session, default_password)
            force_password_reset_default = get_force_password_reset_default(session)
            set_force_password_reset_default(session, force_password_reset_default)
            return JSONResponse(
                content={
                    "default_password": default_password,
                    "force_password_reset_default": force_password_reset_default,
                }
            )

    @router.patch("/settings")
    def admin_update_settings(request: Request, payload: dict = Body(default={})) -> Response:
        try:
            require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        candidate = str(payload.get("default_password") or "").strip()
        force_password_reset_default = as_bool(payload.get("force_password_reset_default"), default=True)
        if len(candidate) < 4:
            return JSONResponse(status_code=400, content={"error": "Default password must be at least 4 characters."})
        with store.begin() as session:
            updated = set_default_password(session, candidate)
            updated_force_reset = set_force_password_reset_default(session, force_password_reset_default)
            return JSONResponse(
                content={
                    "status": "updated",
                    "default_password": updated,
                    "force_password_reset_default": updated_force_reset,
                }
            )

    @router.post("/users")
    def admin_add_user(request: Request, payload: dict = Body(default={})) -> Response:
        try:
            require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})

        try:
            username, username_key = clean_user_id(payload.get("username"))
            email = clean_email(payload.get("email"))
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        try:
            with store.begin() as session:
                if session.query(User).filter(or_(User.email == email, User.username_key == username_key,
                        and_(User.username_key.is_(None), func.lower(User.email) == username_key))).first():
                    return JSONResponse(status_code=409, content={"error": "User ID or email already exists."})
                new_user = User(id=str(uuid4()), email=email, username=username, username_key=username_key,
                    password_hash=password_record(get_default_password(session)),
                    is_admin=as_bool(payload.get("is_admin"), default=False),
                    force_password_reset=get_force_password_reset_default(session), is_active=True,
                    created_at=datetime.now(timezone.utc))
                session.add(new_user)
                session.flush()
                result = serialize_user(new_user)
        except IntegrityError:
            return JSONResponse(status_code=409, content={"error": "User ID or email already exists."})
        return JSONResponse(content={"status": "created", "user": result})

    @router.patch("/users/{user_id}")
    def admin_update_user(user_id: str, request: Request, payload: dict = Body(default={})) -> Response:
        try:
            admin_user = require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        try:
            username = clean_user_id(payload["username"]) if "username" in payload else None
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        if "is_active" in payload and not isinstance(payload["is_active"], bool):
            return JSONResponse(status_code=400, content={"error": "Account lock must be true or false."})
        status = payload.get("status")
        if "status" in payload and (status not in ("Active", "Suspended", "Archive") or "is_active" in payload):
            return JSONResponse(status_code=400, content={"error": "Choose one valid account status."})
        if "is_active" in payload:
            status = "Active" if payload["is_active"] else "Suspended"
        if user_id == admin_user.id:
            if "is_admin" in payload and not as_bool(payload["is_admin"], default=True):
                return JSONResponse(status_code=400, content={"error": "You cannot remove your own admin access."})
            if status in ("Suspended", "Archive"):
                return JSONResponse(status_code=400, content={"error": "You cannot lock your own account."})
        try:
            with store.begin() as session:
                target = session.query(User).filter_by(id=user_id).with_for_update().first()
                if target is None:
                    return JSONResponse(status_code=404, content={"error": "User not found."})
                email = target.email
                if "email" in payload and payload["email"] != target.email:
                    try:
                        email = clean_email(payload["email"])
                    except ValueError as exc:
                        return JSONResponse(status_code=400, content={"error": str(exc)})
                if username:
                    if session.query(User).filter(User.id != user_id, or_(User.username_key == username[1],
                            and_(User.username_key.is_(None), func.lower(User.email) == username[1]))).first():
                        return JSONResponse(status_code=409, content={"error": "User ID already exists."})
                    target.username, target.username_key = username
                target.email = email
                if "is_admin" in payload:
                    target.is_admin = as_bool(payload["is_admin"], default=bool(target.is_admin))
                if "force_password_reset" in payload:
                    target.force_password_reset = as_bool(payload["force_password_reset"], default=bool(target.force_password_reset))
                if status:
                    target.is_active = status == "Active"
                    target.is_archived = status == "Archive"
                reset = as_bool(payload.get("reset_password"), default=False)
                if reset:
                    target.password_hash = password_record(get_default_password(session))
                    target.force_password_reset = True
                if reset or not target.is_active:
                    session.query(UserSession).filter_by(user_id=user_id).delete(synchronize_session=False)
                session.flush()
                result = serialize_user(target)
        except IntegrityError:
            return JSONResponse(status_code=409, content={"error": "User ID or email already exists."})
        return JSONResponse(content={"status": "updated", "user": result})

    @router.delete("/users/{user_id}")
    def admin_delete_user(user_id: str, request: Request, confirmed: bool = False) -> Response:
        try:
            admin_user = require_admin(request)
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        if user_id == admin_user.id:
            return JSONResponse(status_code=400, content={"error": "You cannot delete your own account."})

        if not confirmed:
            return JSONResponse(status_code=400, content={"error": "Confirm deletion before removing this user."})
        with store.begin() as session:
            target = session.query(User).filter_by(id=user_id).with_for_update().first()
            if target is None:
                return JSONResponse(status_code=404, content={"error": "User not found."})
            session.query(UserSession).filter(UserSession.user_id == user_id).delete(synchronize_session=False)
            session.delete(target)
            return JSONResponse(content={"status": "deleted", "user_id": user_id})

    return router
