"""Exception hierarchy for the enquiry extractor.

Distinct types let callers retry transport failures (`ProviderError`) without
also retrying prompt / model problems (`MalformedResponseError`), and surface
config issues with a clear remediation message.
"""


class ExtractionError(Exception):
    """Base class for any failure raised by `extract_enquiry`."""


class ConfigurationError(ExtractionError):
    """A required environment variable is missing or invalid."""


class ProviderError(ExtractionError):
    """The inference API rejected the call or could not be reached.

    Wraps auth failures, rate limits, network errors, 4xx/5xx responses.
    The original SDK exception is preserved as `__cause__`.
    """


class MalformedResponseError(ExtractionError):
    """The model replied, but the output wasn't valid JSON or didn't match the schema."""
