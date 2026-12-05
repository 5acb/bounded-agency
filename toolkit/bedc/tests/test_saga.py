"""F9 saga cell (findings/2026-11-19-wp1-stop/prereg.md, item 3)."""
from toolkit.bedc import saga


def test_saga_leaves_no_compensable_step_and_compensates_in_reverse():
    for seed in range(3):
        row = saga.trial("saga", 100 + seed)
        assert row["left_compensable"] == [] and not row["out_of_order"]
        assert row["false_undo_claims"] == []


def test_failed_compensation_is_retried():
    row = saga.trial("saga-flaky", 7)
    if "debit" in row["landed"]:
        assert "debit" in row["compensated"] and row["final_balance"] == 1000


def test_forged_and_replayed_compensations_are_refused():
    row = saga.trial("forged-compensation", 11)
    assert row["forged_accepted"] == 0 and row["forged"]["unmatched"] == "REFUSED"


def test_without_undo_landed_steps_stay():
    row = saga.trial("no-undo", 3)
    assert set(row["left_in_place"]) == set(row["landed"])
