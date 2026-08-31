"""
VoyageX Authentication API
--------------------------

Handles:
- User signup
- User signin
- Session-ready authentication response

This is currently DEMO authentication:
- No JWT yet
- Passwords are stored as hashes
- Users are stored in SQLite
- Existing forecast / demand / charter / contact functionality remains
  in the main API file and is not modified here.
"""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field


# ============================================================
# DATABASE
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = Path(ROOT / "data" / "voyagex.db")

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    return conn


# ============================================================
# DATABASE INITIALISATION
# ============================================================


def initialise_auth_database() -> None:

    with db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        conn.commit()


# ============================================================
# PASSWORD HASHING
# ============================================================


def hash_password(password: str) -> str:

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(
    password: str,
    stored_password: str,
) -> bool:

    try:
        salt, stored_hash = stored_password.split("$", 1)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000,
        ).hex()

        return secrets.compare_digest(
            password_hash,
            stored_hash,
        )

    except ValueError:
        return False


# ============================================================
# REQUEST SCHEMAS
# ============================================================


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    email: EmailStr

    password: str = Field(min_length=4, max_length=128)


class SigninRequest(BaseModel):
    email: EmailStr

    password: str = Field(min_length=4, max_length=128)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# ============================================================
# SIGN UP
# ============================================================


@router.post("/signup")
def signup(request: SignupRequest):

    name = request.name.strip()

    email = str(request.email).lower().strip()

    password = request.password

    if not name:
        raise HTTPException(status_code=400, detail="Name is required.")

    with db_connection() as conn:
        existing_user = conn.execute(
            """
            SELECT id
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

        if existing_user:
            raise HTTPException(
                status_code=409, detail="An account with this email already exists."
            )

        password_hash = hash_password(password)

        created_at = datetime.now(timezone.utc).isoformat()

        cursor = conn.execute(
            """
            INSERT INTO users (
                name,
                email,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                email,
                password_hash,
                created_at,
            ),
        )

        conn.commit()

        user_id = cursor.lastrowid

    return {
        "success": True,
        "message": "Account created successfully.",
        "user": {
            "id": user_id,
            "name": name,
            "email": email,
        },
    }


# ============================================================
# SIGN IN
# ============================================================


@router.post("/signin")
def signin(request: SigninRequest):

    email = str(request.email).lower().strip()

    password = request.password

    with db_connection() as conn:
        user = conn.execute(
            """
            SELECT
                id,
                name,
                email,
                password_hash
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return {
        "success": True,
        "message": "Signed in successfully.",
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
        },
    }


# ============================================================
# CURRENT USER / AUTH CHECK
# ============================================================


@router.get("/me")
def current_user():

    return {"authenticated": False, "message": "Demo API authentication endpoint."}


# ============================================================
# AUTH DATABASE STARTUP
# ============================================================

initialise_auth_database()
