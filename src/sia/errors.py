"""Structured errors for Sia. Every failure is explicit and machine-readable."""
from __future__ import annotations


class SiaError(Exception):
    code = "sia_error"
    status = 400

    def __init__(self, message, *, code=None, details=None, status=None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status:
            self.status = status
        self.details = details or {}

    def to_dict(self):
        return {"error": {"code": self.code, "message": self.message,
                          "details": self.details}}


class ValidationError(SiaError):
    code = "validation_error"


class NotFoundError(SiaError):
    code = "not_found"
    status = 404


class PermissionDenied(SiaError):
    code = "permission_denied"
    status = 403


class NetworkDisabled(SiaError):
    code = "network_disabled"
    status = 403


class DependencyMissing(SiaError):
    code = "dependency_missing"
    status = 501


class ExecutionError(SiaError):
    code = "execution_error"
    status = 500


class VersionMismatch(SiaError):
    code = "version_mismatch"
    status = 409
