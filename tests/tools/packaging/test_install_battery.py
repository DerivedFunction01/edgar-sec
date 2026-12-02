"""The install battery's bookkeeping: leg verdicts aggregate their checks,
and the probes cover the installed contract.
"""

from __future__ import annotations

from edgar_sec.tools.packaging.install_battery import LegResult


def test_a_leg_passes_only_when_every_check_passes() -> None:
    leg = LegResult(name="wheel", proves="the wheel")
    leg.check("one", True)
    assert leg.passed
    leg.check("two", False, "detail")
    assert not leg.passed
    assert leg.checks[-1] == "FAIL two detail"


def test_the_probes_cover_the_installed_contract() -> None:
    from edgar_sec.tools.packaging import install_battery

    assert not hasattr(install_battery, "_COHORT_PROBE")
    assert "archived_taxonomies" in install_battery._TAXONOMY_PROBE
    assert "load_slice" not in install_battery._TAXONOMY_PROBE
    assert "package_data_status" in install_battery._PRESENCE_PROBE
    assert "taxonomy_dir_present" in install_battery._PRESENCE_PROBE
    assert "edgar_sec.tools" in install_battery._IMPORT_SWEEP


def test_the_facade_legs_pin_the_installed_contract() -> None:
    import inspect

    from edgar_sec.tools.packaging import install_battery

    assert install_battery._EXPECTED_OPERATIONS == 64
    assert install_battery._SEED_REFUSAL == "seed refused"
    assert "filing-catalog materialize" in install_battery._CATALOG_ROUTE
    exercise = inspect.getsource(install_battery._exercise_installed)
    for named_check in (
        "operation registry count",
        "snapshot_tag",
        "classic host refuses an unconstrained fetch",
        "classic host codes the missing filing catalog",
        "operator codes the missing filing catalog",
    ):
        assert named_check in exercise


def test_the_live_layer_is_named_and_off_by_default() -> None:
    import inspect

    from edgar_sec.tools.packaging import install_battery

    signature = inspect.signature(install_battery.run_battery)
    assert signature.parameters["live"].default is False
    live = inspect.getsource(install_battery._exercise_live)
    for named_check in (
        "live fast fetch",
        "live seeded-set config completes on the fast drive",
        "live EFTS search",
        "live company profile",
    ):
        assert named_check in live
    assert install_battery._SEEDED_SET_CONFIG["operations"][0]["op"] == "fetch"
    assert "live first-need taxonomy build" in live


def test_the_lazy_build_probes_pin_the_archive_contract() -> None:
    from edgar_sec.tools.packaging import install_battery

    offline = install_battery._LAZY_BUILD_PROBE
    assert "urllib.request.urlopen" in offline
    assert "load_slice" in offline
    assert "archive_fetch_failure" in offline
    live = install_battery._LAZY_LIVE_PROBE
    assert "load_slice" in live
    assert "taxonomy_archive_cache_dir" in live
