# Code Conventions — archolith-maintenance

## Style

- Python source targets 3.11+ and uses modern type hints.
- Keep line length at or below 120 characters.
- Prefer stdlib-only implementation unless a dependency is explicitly justified.

## Naming

- Public APIs should be domain-neutral; avoid consumer-specific names in shared helpers.
- Lease owners are caller-provided IDs. Do not infer ownership from PID alone.

## File Organization

- Runtime package code lives under `src/archolith_maintenance/`.
- Tests live under `tests/` and should exercise behavior through public APIs.
- Public package documentation lives in the root `README.md`; agent-only maintenance notes stay under `.agent/`.

## Testing

- Run `python -m pytest` from the project root.
- On Windows, if the default temp directory is not writable, set `$env:TMP='C:\tmp'` and `$env:TEMP='C:\tmp'` before running pytest.
- Lease changes should include both single-store and multi-store tests when they affect concurrency, expiry, or ownership semantics.
