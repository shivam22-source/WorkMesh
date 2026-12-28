"""Wire contract for internal Grounded RAG ask in rag-python.

Contract documentation: docs/api/api-contract.md
"""

from typing import List, Literal, Optional

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class RagAskRequest(BaseModel):
    """Request payload for permission-aware Grounded Q&A."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    question: str = Field(
        min_length=1,
        description="User question string.",
    )
    user_id: str = Field(
        validation_alias=AliasChoices("userId", "user_id"),
        serialization_alias="userId",
        min_length=1,
        description="Authenticated employee identity.",
    )
    group_ids: List[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("groupIds", "group_ids"),
        serialization_alias="groupIds",
        description="Team/group memberships resolved for the caller.",
    )
    source_types: Optional[List[str]] = Field(
        default=None,
        validation_alias=AliasChoices("sourceTypes", "source_types"),
        serialization_alias="sourceTypes",
        description="Optional filter by source system (e.g. GITHUB, SLACK, EMAIL).",
    )
    user_name: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("userName", "user_name"),
        serialization_alias="userName",
        description="Optional caller display name for enterprise context awareness.",
    )
    user_title: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("userTitle", "user_title"),
        serialization_alias="userTitle",
        description="Optional caller role/title for enterprise context awareness.",
    )
    user_department: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("userDepartment", "user_department"),
        serialization_alias="userDepartment",
        description="Optional caller department for enterprise context awareness.",
    )


class CitationItem(BaseModel):
    """A citation indicating supporting source evidence for an answer claim."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    source_type: str = Field(
        validation_alias=AliasChoices("sourceType", "source_type"),
        serialization_alias="sourceType",
    )
    title: str
    url: str
    snippet: str


class RagAskResponse(BaseModel):
    """Response payload returned from rag-python Grounded Q&A."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    question: str
    answer: str
    citations: List[CitationItem] = Field(default_factory=list)
    confidence: Literal["LOW", "MEDIUM"]
    status: Literal["ANSWERED", "INSUFFICIENT_EVIDENCE", "ERROR"]
    latency_breakdown_ms: Optional[dict[str, float]] = Field(
        default=None,
        validation_alias=AliasChoices("latencyBreakdownMs", "latency_breakdown_ms"),
        serialization_alias="latencyBreakdownMs",
        description="Timing breakdown in milliseconds across retrieval, reranking, evidence, and LLM.",
    )
