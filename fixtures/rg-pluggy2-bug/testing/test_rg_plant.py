"""RG planted bug: a test that fails on purpose."""
import pluggy


def test_rg_plant_hookspec_marker_project_name() -> None:
    assert pluggy.HookspecMarker("rg").project_name == "not-rg"
