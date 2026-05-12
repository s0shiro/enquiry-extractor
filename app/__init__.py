"""Public API for the enquiry extractor.

Typical usage:

    from enquiry_extractor import extract_enquiry

    result = extract_enquiry(email_body)
    print(result.sender_name, result.urgency, result.summary)
"""

from .exceptions import (
    ConfigurationError,
    ExtractionError,
    MalformedResponseError,
    ProviderError,
)
from .extractor import extract_enquiry
from .schema import EnquiryExtraction, RequestType, UrgencyLevel

__all__ = [
    "extract_enquiry",
    "EnquiryExtraction",
    "RequestType",
    "UrgencyLevel",
    "ExtractionError",
    "ConfigurationError",
    "ProviderError",
    "MalformedResponseError",
]
