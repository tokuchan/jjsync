import shutil

import pytest

requires_jj = pytest.mark.skipif(shutil.which("jj") is None, reason="jj not installed")
