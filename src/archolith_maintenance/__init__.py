"""archolith-maintenance - shared background-maintenance substrate.

Generic, domain-agnostic machinery extracted from the prior cth.mcp.memory
scheduler and kept as a shared Archolith substrate. Current surfaces provide
single-leader leasing and token-accounting helpers for archolith-context,
archolith-filter, archolith-bench, archolith-mcp-audit, and future Mhir
convergence work.
"""

from __future__ import annotations

from archolith_maintenance.lease import SchedulerLeaseStore, SchedulerLeaseStoreProtocol
from archolith_maintenance.token_accounting import (
    TokenCountingMode,
    count_message_content_tokens,
    count_text_tokens,
    estimate_tokens_fallback,
    looks_code_like,
    token_counts_are_estimated,
)

__all__ = [
    "SchedulerLeaseStore",
    "SchedulerLeaseStoreProtocol",
    "TokenCountingMode",
    "count_message_content_tokens",
    "count_text_tokens",
    "estimate_tokens_fallback",
    "looks_code_like",
    "token_counts_are_estimated",
]
