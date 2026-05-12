"""Typed schema for the extracted enquiry.

The Pydantic model is the single source of truth: its JSON schema is what the
LLM is asked to produce, and what the response is validated against. Adding,
renaming or constraining a field here automatically updates the prompt — no
duplicated contract to keep in sync.
"""

from enum import Enum

from pydantic import BaseModel, Field


class UrgencyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class RequestType(str, Enum):
    QUOTE_REQUEST = "quote_request"
    SUPPORT = "support"
    COMPLAINT = "complaint"
    MEETING_REQUEST = "meeting_request"
    INFORMATION_REQUEST = "information_request"
    OTHER = "other"


class EnquiryExtraction(BaseModel):
    """The structured shape returned by `extract_enquiry`."""

    sender_name: str | None = Field(
        description="Full name of the sender if explicitly present in the text; null if not stated.",
    )
    request_type: RequestType = Field(
        description="The kind of request the sender is making.",
    )
    urgency: UrgencyLevel = Field(
        description="Urgency inferred from tone and explicit deadlines.",
    )
    summary: str = Field(
        min_length=1,
        max_length=240,
        description="A single-sentence summary of the enquiry, at most 240 characters.",
    )
