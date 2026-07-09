from pathlib import Path

import pytest

from jjsync.config import resolve_remotes


@pytest.mark.unit
def test_flag_wins_over_config_and_becomes_single_item_list(tmp_path: Path):
    (tmp_path / ".jjsync.toml").write_text('[targets.main]\nremotes = ["origin", "nas"]\n')

    assert resolve_remotes(tmp_path, "main", "laptop") == ["laptop"]


@pytest.mark.unit
def test_falls_back_to_config_remotes_list_when_flag_omitted(tmp_path: Path):
    (tmp_path / ".jjsync.toml").write_text('[targets.main]\nremotes = ["origin", "nas"]\n')

    assert resolve_remotes(tmp_path, "main", None) == ["origin", "nas"]


@pytest.mark.unit
def test_clear_error_when_neither_flag_nor_config_available(tmp_path: Path):
    with pytest.raises(ValueError, match="--remote"):
        resolve_remotes(tmp_path, "main", None)
