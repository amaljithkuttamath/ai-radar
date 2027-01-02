from pathlib import Path

import pytest

from radar_next.dev_checks.run_public_checks import PRIVATE_FIXTURE_ONLY, PYTHON_GROUPS, plan


def scaffold(root: Path):
    for group in PYTHON_GROUPS:
        (root / group).mkdir(parents=True, exist_ok=True)
    public = root / "radar_next/preview/notebook/test_synthetic.js"
    public.write_text("console.log('fixture')")
    for path in PRIVATE_FIXTURE_ONLY:
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("never read this fixture")
    return public.relative_to(root).as_posix()


def test_plan_lists_public_skips_exact_private_without_reads(tmp_path):
    public = scaffold(tmp_path)
    python, js = plan(tmp_path)
    assert python == list(PYTHON_GROUPS)
    assert js == [public]


def test_unassigned_python_test_is_a_hard_failure(tmp_path):
    scaffold(tmp_path)
    extra = tmp_path / "radar_next/new_eval/test_not_in_plan.py"
    extra.parent.mkdir()
    extra.touch()
    with pytest.raises(ValueError, match="Unassigned public Python test paths"):
        plan(tmp_path)


def test_inventory_detects_test_deletion_and_addition(tmp_path):
    import json
    from radar_next.dev_checks.run_public_checks import inventory, verify_inventory
    scaffold(tmp_path)
    python_test = tmp_path / "radar_next/tests/test_public.py"
    python_test.touch()
    _, js = plan(tmp_path)
    pinned = tmp_path / "radar_next/dev_checks/public_test_inventory.json"
    pinned.write_text(json.dumps(inventory(tmp_path, js)))
    verify_inventory(tmp_path, js)
    python_test.unlink()
    with pytest.raises(ValueError, match="inventory changed"):
        verify_inventory(tmp_path, js)
    python_test.touch()
    extra = tmp_path / "radar_next/tests/another_test.py"
    extra.touch()
    with pytest.raises(ValueError, match="inventory changed"):
        verify_inventory(tmp_path, js)
