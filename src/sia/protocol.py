"""Sia Research Protocol (SRP) 1.0 — see lab.OPERATION_SPECS / lab.dispatch
and PROTOCOL_SPECIFICATION.md. The machine-readable contract is also
available at runtime via the sia.protocol.describe operation.

Repository: https://github.com/YuhanLabsAI/Sia
"""
from .lab import (OPERATIONS, OPERATION_SPECS, ERROR_CODES,
                  PROTOCOL_VERSION, dispatch, protocol_description)

__all__ = ["OPERATIONS", "OPERATION_SPECS", "ERROR_CODES",
           "PROTOCOL_VERSION", "dispatch", "protocol_description"]
