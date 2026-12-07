class BidLensError(Exception):
    """Base application error with HTTP status and safe user-facing message."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class BadRequestError(BidLensError):
    def __init__(self, message: str, code: str = "invalid_request") -> None:
        super().__init__(message, status_code=400, code=code)


class PayloadTooLargeError(BidLensError):
    def __init__(self, message: str, code: str = "payload_too_large") -> None:
        super().__init__(message, status_code=413, code=code)


class UnprocessableDocumentError(BidLensError):
    def __init__(self, message: str, code: str = "unprocessable_document") -> None:
        super().__init__(message, status_code=422, code=code)


class RateLimitError(BidLensError):
    def __init__(self, message: str = "Rate limit exceeded. Please retry shortly.") -> None:
        super().__init__(message, status_code=429, code="rate_limit_exceeded")


class UpstreamAIError(BidLensError):
    def __init__(
        self,
        message: str = "AI extraction service is currently unavailable.",
        status_code: int = 502,
        code: str = "upstream_ai_error",
    ) -> None:
        super().__init__(message, status_code=status_code, code=code)


class AnalysisTimeoutError(BidLensError):
    def __init__(self, message: str = "Analysis timed out. Try a shorter searchable PDF.") -> None:
        super().__init__(message, status_code=504, code="analysis_timeout")
