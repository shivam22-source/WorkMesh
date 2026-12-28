"""Deterministic and JWT-based user context provider for WorkMesh.

Supports two authentication modes:
- "prod" (default): Strict fail-closed JWT authentication via PyJWT. Rejects
  header-based identity forging (X-User-Id, X-User-Role, X-User-Groups).
- "dev": Header-based simulation allowing deterministic testing and local debugging,
  with fallback to employee_42.
"""

import logging
from dataclasses import dataclass, field
from typing import Annotated, Optional, Set

import jwt
from fastapi import Depends, Header, Request

from app.common.config import Settings, get_settings

logger = logging.getLogger(__name__)


class AccessDeniedError(Exception):
    """Raised when an operation is forbidden due to role or permission restrictions (403)."""

    def __init__(self, message: str = "Access denied"):
        super().__init__(message)
        self.message = message


class AuthenticationRequiredError(Exception):
    """Raised when authentication credentials are missing, invalid, or forged in prod mode (401)."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message)
        self.message = message


@dataclass(frozen=True)
class UserContext:
    user_id: str
    email: str
    name: str
    role: str
    group_ids: Set[str] = field(default_factory=set)
    title: str = ""
    department: str = ""


DEFAULT_USER_ID = "employee_42"
DEFAULT_EMAIL = "alex.engineer@company.internal"
DEFAULT_NAME = "Alex Mercer"
DEFAULT_ROLE = "ENGINEER"
DEFAULT_GROUPS = {"group_engineering", "group_backend", "group_all_staff"}

# Single source of truth for dev-mode enterprise personas (matched by frontend/src/config/demoUsers.js)
ENTERPRISE_PERSONAS = {
    "exec_01": {
        "email": "maya.patel@company.internal",
        "name": "Maya Patel",
        "role": "EXECUTIVE",
        "title": "VP of Engineering & Operations",
        "department": "Executive",
        "groups": {
            "all",
            "eng",
            "leadership",
            "group_executives",
            "group_finance",
            "group_security",
            "group_engineering",
            "group_backend",
            "group_all_staff",
        },
    },
    "employee_42": {
        "email": "alex.engineer@company.internal",
        "name": "Alex Mercer",
        "role": "ENGINEER",
        "title": "Staff Backend Engineer",
        "department": "Payments & Platform",
        "groups": {"all", "eng", "group_engineering", "group_backend", "group_all_staff"},
    },
    "employee_carol": {
        "email": "carol.security@company.internal",
        "name": "Carol Chen",
        "role": "SECURITY",
        "title": "Principal Security Engineer",
        "department": "Trust & Compliance",
        "groups": {"all", "eng", "security", "group_security", "group_engineering", "group_all_staff"},
    },
    "employee_dave": {
        "email": "dave.intern@company.internal",
        "name": "Dave Lin",
        "role": "INTERN",
        "title": "Engineering Intern",
        "department": "Developer Experience",
        "groups": {"all", "eng"},
    },
    "employee_bob": {
        "email": "bob.architect@company.internal",
        "name": "Bob Vance",
        "role": "ARCHITECT",
        "title": "Principal Systems Architect",
        "department": "Core Architecture",
        "groups": {"all", "eng", "group_engineering", "group_backend", "group_all_staff"},
    },
    "employee_admin": {
        "email": "sam.admin@company.internal",
        "name": "Sam Rivera",
        "role": "ADMIN",
        "title": "Platform Admin & Staff SRE",
        "department": "Infrastructure",
        "groups": {"all", "eng", "security", "group_engineering", "group_backend", "group_security", "group_all_staff"},
    },
}


def _decode_jwt_token(token: str, settings: Settings) -> UserContext:
    """Decode and validate a signed JWT token against explicit algorithms and TTL bounds."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        logger.warning("jwt_header_invalid err=%s", exc)
        raise AuthenticationRequiredError("Invalid token header")

    alg = str(header.get("alg") or "").strip()
    if not alg or alg.lower() == "none" or alg not in settings.allowed_jwt_algorithms:
        logger.warning("jwt_algorithm_rejected alg=%s allowed=%s", alg, settings.allowed_jwt_algorithms)
        raise AuthenticationRequiredError("Unsupported or disallowed JWT signing algorithm")

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=settings.allowed_jwt_algorithms,
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        logger.warning("jwt_token_expired")
        raise AuthenticationRequiredError("Token has expired")
    except jwt.MissingRequiredClaimError as exc:
        logger.warning("jwt_missing_required_claim err=%s", exc)
        raise AuthenticationRequiredError(f"Token missing required claim: {exc.claim}")
    except jwt.InvalidTokenError as exc:
        logger.warning("jwt_token_invalid err=%s", exc)
        raise AuthenticationRequiredError("Invalid token signature or payload")

    user_id = str(payload.get("sub") or "").strip()
    if not user_id:
        raise AuthenticationRequiredError("Token claims missing required user identifier ('sub')")

    # Enforce JWT_MAX_TTL_SECONDS using (exp - iat) when iat is present
    exp_val = payload.get("exp")
    iat_val = payload.get("iat")
    if not isinstance(exp_val, (int, float)):
        raise AuthenticationRequiredError("Token 'exp' claim must be numeric")
    if iat_val is not None:
        if not isinstance(iat_val, (int, float)):
            raise AuthenticationRequiredError("Token 'iat' claim must be numeric")
        if (exp_val - iat_val) > settings.jwt_max_ttl_seconds:
            logger.warning(
                "jwt_ttl_exceeded ttl=%s max_ttl=%s",
                exp_val - iat_val,
                settings.jwt_max_ttl_seconds,
            )
            raise AuthenticationRequiredError(
                f"Token lifetime exceeds JWT_MAX_TTL_SECONDS ({settings.jwt_max_ttl_seconds}s)"
            )

    role = str(payload.get("role") or DEFAULT_ROLE).strip().upper()
    if "groups" in payload and payload["groups"] is not None:
        groups_claim = payload["groups"]
    elif "groupIds" in payload and payload["groupIds"] is not None:
        groups_claim = payload["groupIds"]
    else:
        groups_claim = []

    if not isinstance(groups_claim, list) or not all(isinstance(g, str) for g in groups_claim):
        logger.warning("jwt_invalid_groups_claim type=%s", type(groups_claim).__name__)
        raise AuthenticationRequiredError("Token 'groups' claim must be a list of strings")

    group_ids = {g.strip() for g in groups_claim if g.strip()}

    email = str(payload.get("email") or f"{user_id}@company.internal")
    name = str(payload.get("name") or f"User ({user_id})")

    return UserContext(
        user_id=user_id,
        email=email,
        name=name,
        role=role,
        group_ids=group_ids,
    )


def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_user_id: Optional[str] = Header(None, alias="X-User-Id"),
    x_user_role: Optional[str] = Header(None, alias="X-User-Role"),
    x_user_groups: Optional[str] = Header(None, alias="X-User-Groups"),
    settings: Annotated[Settings, Depends(get_settings)] = None,
) -> UserContext:
    """Resolve authenticated user context according to AUTH_MODE."""
    if settings is None:
        settings = get_settings()

    if settings.is_prod:
        # In prod mode, completely reject any X-User-* simulation headers
        has_sim_headers = bool(
            (x_user_id and x_user_id.strip())
            or (x_user_role and x_user_role.strip())
            or (x_user_groups and x_user_groups.strip())
        )
        if has_sim_headers:
            logger.warning("forged_identity_headers_rejected_in_prod path=%s", request.url.path)
            raise AuthenticationRequiredError("Header-based authentication is forbidden in production mode")

        # Identity MUST come from a signed Bearer JWT
        if not authorization or not authorization.strip():
            logger.warning("missing_authorization_header path=%s", request.url.path)
            raise AuthenticationRequiredError("Missing Authorization header")

        parts = authorization.strip().split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationRequiredError("Invalid Authorization header format. Expected 'Bearer <token>'")

        return _decode_jwt_token(parts[1], settings)

    # Dev mode: Allow JWT if present, otherwise allow headers, otherwise default to employee_42
    if authorization and authorization.strip().lower().startswith("bearer "):
        parts = authorization.strip().split()
        if len(parts) == 2:
            try:
                return _decode_jwt_token(parts[1], settings)
            except AuthenticationRequiredError:
                pass  # Fall through to header resolution in dev mode

    clean_id = x_user_id.strip() if x_user_id and x_user_id.strip() else DEFAULT_USER_ID
    clean_role = x_user_role.strip().upper() if x_user_role and x_user_role.strip() else None

    if x_user_groups is not None:
        groups = {g.strip() for g in x_user_groups.split(",") if g.strip()}
    else:
        groups = set(DEFAULT_GROUPS)

    persona = ENTERPRISE_PERSONAS.get(clean_id.lower())
    if persona is not None:
        return UserContext(
            user_id=clean_id,
            email=persona["email"],
            name=persona["name"],
            role=clean_role or persona["role"],
            group_ids=groups if x_user_groups is not None else set(persona["groups"]),
            title=persona["title"],
            department=persona["department"],
        )

    return UserContext(
        user_id=clean_id,
        email=f"{clean_id}@company.internal",
        name=f"User ({clean_id})",
        role=clean_role or DEFAULT_ROLE,
        group_ids=groups,
    )


def require_admin(
    user: Annotated[UserContext, Depends(get_current_user)],
) -> UserContext:
    """Ensure the current user holds the ADMIN role."""
    if user.role.upper() != "ADMIN":
        logger.warning(
            "access_denied_admin_required user_id=%s role=%s",
            user.user_id,
            user.role,
        )
        raise AccessDeniedError("Access denied: ADMIN role required")
    return user
