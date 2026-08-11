# Changelog — archolith-maintenance

## 2026-07-07 — Launch readiness cleanup

- Added root `README.md`, package readme metadata, license metadata, project URLs, and a minimal GitHub Actions pytest workflow.
- Updated stale memory naming to describe the prior cth.mcp.memory scheduler as provenance and Mhir as the future convergence consumer.
- Added configurable SQLite timeout behavior and made `try_acquire()` / `renew()` return `False` on database-lock timeout.
- Enabled WAL mode during lease-store initialization and added an injectable clock for deterministic expiry tests.
- Fixed same-owner `try_acquire()` to preserve the original `started_at` diagnostic timestamp.
- Added tests for multi-store contention, busy database handling, missing-lease renewals, and `started_at` preservation.
- Documented test conventions and the Windows temp-directory workaround.

## 2026-06-21 — Shared Token Accounting Helper

- Added `archolith_maintenance.token_accounting` as the canonical text-token counting primitive for Archolith projects.
- Exposed shared helpers for text counts, message-content counts, estimated-count detection, and fallback diagnostics.
- Added explicit token-counting modes: `auto`, `fallback`, and `tiktoken`.
- Documented that consumer projects own surface-specific framing/floors while maintenance owns tokenizer selection and fallback policy.

## YYYY-MM-DD — Initial project setup

- Created project skeleton
- Added `.agent/` documentation
- Added LLM instruction files
