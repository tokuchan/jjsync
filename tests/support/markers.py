"""Shared pytest markers."""

import shutil

import pytest

#: Skip a jj-backend test when `jj` isn't on PATH, rather than failing.
requires_jj = pytest.mark.skipif(shutil.which("jj") is None, reason="jj not installed")
