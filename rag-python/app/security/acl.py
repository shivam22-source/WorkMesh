"""Access Control List (ACL) permission evaluation and query builders (AD-04).

Implements the retrieval-level ACL filtering invariant:
- Deny by default: If no explicit READ permission matches, access is denied.
- Permission enforcement: Only 'READ' permission grants retrieval access.
- Supported principals: PUBLIC, USER, GROUP.
"""

import logging
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple, TypeVar

from app.connectors.common.models import AclReference

logger = logging.getLogger(__name__)
_T = TypeVar("_T")


class AclAccessDeniedError(PermissionError):
    """Raised when an agent tool call lacks valid caller identity or attempts scope override."""


def has_read_permission(
    acls: Iterable[AclReference],
    user_id: Optional[str] = None,
    group_ids: Optional[Iterable[str]] = None,
) -> bool:
    """Evaluate whether an identity context has READ permission based on ACL references.

    Rules:
    1. Deny by default: Returns False if acls is empty or no rule grants READ.
    2. Permission check: Only 'READ' (case-insensitive) grants access; 'WRITE', 'ADMIN', etc. do not.
    3. Principal check:
       - PUBLIC: Always grants access if permission is READ.
       - USER: Grants access if principal_id matches user_id.
       - GROUP: Grants access if principal_id matches any identifier in group_ids.
    """
    clean_user = str(user_id).strip() if user_id is not None and str(user_id).strip() else None
    clean_groups: Set[str] = {str(g).strip() for g in group_ids if str(g).strip()} if group_ids else set()

    for acl in acls:
        perm = (acl.permission or "").strip().upper()
        if perm != "READ":
            continue

        p_type = acl.principal_type.value if hasattr(acl.principal_type, "value") else str(acl.principal_type)
        p_type = p_type.strip().upper()
        p_id = (acl.principal_id or "").strip()

        if p_type == "PUBLIC":
            return True
        elif p_type == "USER":
            if clean_user and p_id == clean_user:
                return True
        elif p_type == "GROUP":
            if p_id in clean_groups:
                return True

    return False


def build_acl_where_clause(
    user_id: Optional[str] = None,
    group_ids: Optional[Iterable[str]] = None,
    doc_alias: str = "d",
    chunk_alias: str = "c",
    acl_alias: str = "a",
) -> Tuple[str, List[Any]]:
    """Build a parameterized SQL WHERE fragment that enforces ACL filtering.

    Applies identical semantics to PostgreSQL as has_read_permission:
    - Only READ permission matches.
    - Matches PUBLIC, USER matching user_id, or GROUP matching any in group_ids.
    - Resolves resource_id against SOURCE_RECORD (d.source_record_id),
      DOCUMENT (d.id), or CHUNK (c.id).
    - If user_id is None and group_ids is empty, only PUBLIC READ matches (deny by default for private content).
    """
    clean_user = str(user_id).strip() if user_id is not None and str(user_id).strip() else None
    clean_groups = [str(g).strip() for g in group_ids if str(g).strip()] if group_ids else []

    principal_conditions = [f"{acl_alias}.principal_type = 'PUBLIC'"]
    params: List[Any] = []

    if clean_user:
        principal_conditions.append(f"({acl_alias}.principal_type = 'USER' AND {acl_alias}.principal_id = %s)")
        params.append(clean_user)

    if clean_groups:
        principal_conditions.append(f"({acl_alias}.principal_type = 'GROUP' AND {acl_alias}.principal_id = ANY(%s))")
        params.append(clean_groups)

    principals_sql = " OR ".join(principal_conditions)

    # Split into 3 separate equality-keyed EXISTS checks so PostgreSQL uses the
    # partial composite index idx_acl_read_lookup (resource_type, resource_id, principal_type, principal_id)
    # instead of a multi-million-row Nested Loop Semi Join with OR join filters.
    p_src = list(params)
    p_doc = list(params)
    p_chk = list(params)

    clause = f"""(
        EXISTS (
            SELECT 1 FROM acl_references {acl_alias}
            WHERE UPPER({acl_alias}.permission) = 'READ'
              AND {acl_alias}.resource_type = 'SOURCE_RECORD'
              AND {acl_alias}.resource_id = {doc_alias}.source_record_id
              AND ({principals_sql})
        )
        OR EXISTS (
            SELECT 1 FROM acl_references {acl_alias}
            WHERE UPPER({acl_alias}.permission) = 'READ'
              AND {acl_alias}.resource_type = 'DOCUMENT'
              AND {acl_alias}.resource_id = {doc_alias}.id
              AND ({principals_sql})
        )
        OR EXISTS (
            SELECT 1 FROM acl_references {acl_alias}
            WHERE UPPER({acl_alias}.permission) = 'READ'
              AND {acl_alias}.resource_type = 'CHUNK'
              AND {acl_alias}.resource_id = {chunk_alias}.id
              AND ({principals_sql})
        )
    )"""

    return clause, p_src + p_doc + p_chk


class SqlAclMiddleware:
    """Fail-closed SQL ACL middleware gating every agent tool invocation.

    Guarantees:
    - Denies execution when caller identity (user_id) is missing or blank.
    - Blocks any attempt to override user_id/group_ids via tool arguments.
    - Builds a parameterized SQL ACL WHERE scope via build_acl_where_clause before
      invoking any data-fetching tool, ensuring caller identity is always propagated.
    """

    def __init__(
        self,
        user_id: Optional[str],
        group_ids: Optional[Iterable[str]] = None,
    ):
        self.user_id: str = str(user_id).strip() if user_id is not None else ""
        self.group_ids: Tuple[str, ...] = tuple(
            str(g).strip() for g in (group_ids or []) if str(g).strip()
        )
        self.last_check: Optional[Dict[str, Any]] = None

    def authorize(self) -> Tuple[str, List[str]]:
        """Validate caller identity fail-closed and return normalized (user_id, group_ids)."""
        if not self.user_id:
            logger.warning("sql_acl_middleware_denied reason=missing_user_id")
            raise AclAccessDeniedError(
                "ACL middleware denied access: authenticated user_id is required."
            )
        return self.user_id, list(self.group_ids)

    def build_sql_scope(
        self,
        doc_alias: str = "d",
        chunk_alias: str = "c",
        acl_alias: str = "a",
    ) -> Tuple[str, List[Any]]:
        """Build the parameterized SQL ACL WHERE clause for the authenticated caller."""
        uid, gids = self.authorize()
        return build_acl_where_clause(
            user_id=uid,
            group_ids=gids,
            doc_alias=doc_alias,
            chunk_alias=chunk_alias,
            acl_alias=acl_alias,
        )

    def execute(
        self,
        tool_name: str,
        fn: Callable[..., _T],
        **kwargs: Any,
    ) -> _T:
        """Gate a read-only tool call with fail-closed identity and SQL ACL scope enforcement."""
        uid, gids = self.authorize()

        if "user_id" in kwargs or "group_ids" in kwargs:
            logger.warning(
                "sql_acl_middleware_blocked_override tool=%s user_id=%s",
                tool_name,
                uid,
            )
            raise AclAccessDeniedError(
                f"ACL middleware blocked identity override attempt on tool '{tool_name}'."
            )

        acl_clause, acl_params = self.build_sql_scope()
        self.last_check = {
            "tool": tool_name,
            "user_id": uid,
            "group_count": len(gids),
            "param_count": len(acl_params),
            "has_sql_clause": bool(acl_clause.strip()),
        }
        logger.debug(
            "sql_acl_middleware_authorized tool=%s user_id=%s groups=%d sql_params=%d",
            tool_name,
            uid,
            len(gids),
            len(acl_params),
        )
        return fn(user_id=uid, group_ids=gids, **kwargs)
