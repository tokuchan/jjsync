from pathlib import Path

import pytest

from jjsync.config import resolve_node_id


@pytest.mark.unit
def test_flag_wins_over_config_file(tmp_path: Path):
    (tmp_path / ".jjsync.toml").write_text('node_id = "from-config"\n')

    assert resolve_node_id(tmp_path, "from-flag") == "from-flag"


@pytest.mark.unit
def test_falls_back_to_config_file_when_flag_omitted(tmp_path: Path):
    (tmp_path / ".jjsync.toml").write_text('node_id = "from-config"\n')

    assert resolve_node_id(tmp_path, None) == "from-config"


@pytest.mark.unit
def test_clear_error_when_neither_flag_nor_config_available(tmp_path: Path):
    with pytest.raises(ValueError, match="--node-id"):
        resolve_node_id(tmp_path, None)
