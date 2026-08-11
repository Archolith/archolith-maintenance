"""Behavior-parity tests for the single-leader SchedulerLeaseStore."""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

from archolith_maintenance.lease import SchedulerLeaseStore


def _store(tmp_path: Path) -> SchedulerLeaseStore:
    return SchedulerLeaseStore(db_path=tmp_path / "leases.db")


def test_acquire_free_lease(tmp_path):
    s = _store(tmp_path)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True


def test_second_owner_blocked_while_held(tmp_path):
    s = _store(tmp_path)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True
    assert s.try_acquire(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60) is False


def test_same_owner_reacquire_is_renew(tmp_path):
    s = _store(tmp_path)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True
    # Same owner can always (re)acquire — it is effectively a renew.
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True


def test_same_owner_reacquire_preserves_started_at(tmp_path):
    s = _store(tmp_path)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True
    first = s.fetch(lease_name="L")
    assert first is not None

    time.sleep(0.01)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=2, lease_duration_s=60) is True
    second = s.fetch(lease_name="L")

    assert second is not None
    assert second["started_at"] == first["started_at"]
    assert second["owner_pid"] == 2


def test_expired_lease_can_be_taken_by_other(tmp_path):
    s = _store(tmp_path)
    # 1-second floor; acquire with a tiny duration, then wait it out.
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=0.0) is True
    time.sleep(1.2)
    assert s.try_acquire(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60) is True
    info = s.fetch(lease_name="L")
    assert info is not None and info["owner_id"] == "b"


def test_renew_only_by_owner(tmp_path):
    s = _store(tmp_path)
    s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60)
    assert s.renew(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is True
    assert s.renew(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60) is False


def test_renew_missing_lease_returns_false(tmp_path):
    s = _store(tmp_path)
    assert s.renew(lease_name="missing", owner_id="a", owner_pid=1, lease_duration_s=60) is False


def test_release_frees_lease(tmp_path):
    s = _store(tmp_path)
    s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60)
    s.release(lease_name="L", owner_id="a")
    assert s.fetch(lease_name="L") is None
    assert s.try_acquire(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60) is True


def test_release_by_non_owner_is_noop(tmp_path):
    s = _store(tmp_path)
    s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60)
    s.release(lease_name="L", owner_id="b")  # not the owner
    info = s.fetch(lease_name="L")
    assert info is not None and info["owner_id"] == "a"


def test_force_acquire_takes_and_returns_previous(tmp_path):
    s = _store(tmp_path)
    s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60)
    previous = s.force_acquire(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60)
    assert previous is not None and previous["owner_id"] == "a"
    info = s.fetch(lease_name="L")
    assert info is not None and info["owner_id"] == "b"


def test_force_acquire_on_free_lease_returns_none(tmp_path):
    s = _store(tmp_path)
    previous = s.force_acquire(lease_name="L", owner_id="b", owner_pid=2, lease_duration_s=60)
    assert previous is None
    assert s.fetch(lease_name="L")["owner_id"] == "b"


def test_fetch_reports_expired_flag(tmp_path):
    s = _store(tmp_path)
    s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=0.0)
    time.sleep(1.2)
    info = s.fetch(lease_name="L")
    assert info is not None and info["expired"] is True


def test_expiry_uses_injected_clock(tmp_path):
    now = 1000.0

    def clock() -> float:
        return now

    s = SchedulerLeaseStore(db_path=tmp_path / "leases.db", clock=clock)
    assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=10) is True
    info = s.fetch(lease_name="L")
    assert info is not None and info["expired"] is False

    now = 1010.0
    info = s.fetch(lease_name="L")
    assert info is not None and info["expired"] is True


def test_distinct_lease_names_are_independent(tmp_path):
    s = _store(tmp_path)
    assert s.try_acquire(lease_name="L1", owner_id="a", owner_pid=1, lease_duration_s=60) is True
    assert s.try_acquire(lease_name="L2", owner_id="b", owner_pid=2, lease_duration_s=60) is True


def test_concurrent_acquire_exactly_one_winner(tmp_path):
    db_path = tmp_path / "leases.db"
    s1 = SchedulerLeaseStore(db_path=db_path)
    s2 = SchedulerLeaseStore(db_path=db_path)
    assert s1.fetch(lease_name="bootstrap") is None
    assert s2.fetch(lease_name="bootstrap") is None
    barrier = threading.Barrier(2)
    result_lock = threading.Lock()
    results: list[bool] = []
    errors: list[BaseException] = []

    def acquire(store: SchedulerLeaseStore, owner_id: str, owner_pid: int) -> None:
        try:
            barrier.wait()
            result = store.try_acquire(
                lease_name="L",
                owner_id=owner_id,
                owner_pid=owner_pid,
                lease_duration_s=60,
            )
        except BaseException as exc:
            with result_lock:
                errors.append(exc)
        else:
            with result_lock:
                results.append(result)

    t1 = threading.Thread(target=acquire, args=(s1, "a", 1))
    t2 = threading.Thread(target=acquire, args=(s2, "b", 2))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert errors == []
    assert results.count(True) == 1
    assert results.count(False) == 1


def test_try_acquire_returns_false_when_database_locked(tmp_path):
    db_path = tmp_path / "leases.db"
    s = SchedulerLeaseStore(db_path=db_path, sqlite_timeout_s=0.01)
    assert s.fetch(lease_name="L") is None

    lock_conn = sqlite3.connect(db_path)
    try:
        lock_conn.execute("BEGIN IMMEDIATE")
        assert s.try_acquire(lease_name="L", owner_id="a", owner_pid=1, lease_duration_s=60) is False
    finally:
        lock_conn.rollback()
        lock_conn.close()
