# archolith-maintenance

Shared Archolith maintenance helpers for cross-process single-leader leasing and token accounting.

The package is intentionally small. `SchedulerLeaseStore` provides SQLite-backed lease ownership for background workers that must elect exactly one active leader per lease name. `token_accounting` provides the canonical Archolith fallback token-counting policy used by sibling projects.

## Install

This package is currently consumed as a source dependency from the Archolith workspace:

```powershell
python -m pip install -e .
```

For development:

```powershell
python -m pip install -e ".[dev]"
```

## Lease Example

```python
from pathlib import Path

from archolith_maintenance import SchedulerLeaseStore

leases = SchedulerLeaseStore(db_path=Path("state") / "maintenance.sqlite3")

if leases.try_acquire(
    lease_name="curator-worker",
    owner_id="worker-1",
    owner_pid=12345,
    lease_duration_s=60,
):
    try:
        # Run the single-leader maintenance pass.
        leases.renew(
            lease_name="curator-worker",
            owner_id="worker-1",
            owner_pid=12345,
            lease_duration_s=60,
        )
    finally:
        leases.release(lease_name="curator-worker", owner_id="worker-1")
```

The caller owns the SQLite database path. Parent directories are created lazily on first use, and the store enables SQLite WAL mode during initialization. A lease expires when `lease_expires_at <= time.time()`, and another owner may acquire it after expiry. `try_acquire` and `renew` return `False` when the database is busy beyond the configured SQLite timeout. Tests may pass a custom `clock` callable to `SchedulerLeaseStore`.

## Token Accounting

```python
from archolith_maintenance import count_text_tokens, token_counts_are_estimated

tokens = count_text_tokens("hello world")
estimated = token_counts_are_estimated()
```

When `tiktoken` is available, token counts use the requested encoding. Without it, the package falls back to the shared Archolith heuristic: prose uses a roughly four-character token estimate, while code/config-heavy text uses a more conservative estimate.

## Status

`archolith-maintenance` is an internal Archolith package and is not currently published on PyPI. Package metadata declares `LicenseRef-PolyForm-Noncommercial-1.0.0`, matching the sibling launch-track packages.
