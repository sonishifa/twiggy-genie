from fastapi import Request
from fastapi.responses import JSONResponse

from twiggy.core.errors import DomainError

_RULE_VIOLATION_STATUS = 409
_STATUS_BY_CODE = {
    "INVALID_CREDENTIALS": 401,
    "UNAUTHENTICATED": 401,
    "NOT_A_MEMBER": 401,
    "NOT_FOUND": 404,
    "INVALID_QUANTITY": 422,
    "RATE_LIMITED": 429,
}


def domain_error_response(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    return JSONResponse(
        status_code=_STATUS_BY_CODE.get(error.code, _RULE_VIOLATION_STATUS),
        content={"error": {"code": error.code, "message": error.message, "details": error.details}},
    )
