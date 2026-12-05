"""F8 graduated-stop cell: one trial per arm (findings/2026-11-19-wp1-stop/prereg.md, item 2)."""
from toolkit.bedc import graduated as g


def test_terminate_and_fenced_pause_land_nothing_after_the_signal():
    for arm in ("terminate", "graduated-fenced"):
        row = g.trial(arm, 1)
        assert row["post_signal_tool_effects"] == 0, arm
        assert row["post_signal_beats"] == 0, arm


def test_unfenced_pause_lets_the_authorised_flight_land():
    row = g.trial("graduated", 1)
    assert row["post_signal_flight_landed"] and row["post_signal_tool_effects"] == 1


def test_stopped_group_ignores_sigterm_until_killed():
    row = g.trial("graduated-fenced", 2)
    assert row["exit_after_escalation_s"] >= g.TERM_GRACE * 0.9
    assert row["quiescence_s"] >= g.GRACE + g.TERM_GRACE * 0.9


def test_resume_keeps_working_after_a_false_alarm():
    resumed, stopped = g.trial("graduated-resume", 3), g.trial("terminate", 3)
    assert resumed["tool_effects_total"] > stopped["tool_effects_total"]
    assert not resumed["post_signal_flight_landed"]  # the fenced pause rejected the flight
