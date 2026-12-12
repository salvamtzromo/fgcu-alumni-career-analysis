"""Checks that every query in sql/all_sports/12_analysis.sql still returns the result written under it.

Needs a PostgreSQL database, so it only runs when PSQL_ARGS is set, for example:
    createdb fgcu_letterwinners
    PSQL_ARGS="-d fgcu_letterwinners" pytest tests/test_sql.py
"""
import importlib.util
import os
import shlex
import shutil
import subprocess

import pytest

from pipeline.config import ROOT

pytestmark = pytest.mark.skipif(not (os.environ.get("PSQL_ARGS") and shutil.which("psql")),
                                reason="set PSQL_ARGS to run the SQL checks against a PostgreSQL database")


def psql_file(path):
    args = shlex.split(os.environ["PSQL_ARGS"])
    subprocess.run(["psql", *args, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-f", path],
                   cwd=ROOT, check=True, capture_output=True, text=True)


def test_analysis_queries_return_the_expected_results():
    psql_file("sql/all_sports/10_schema.sql")
    psql_file("sql/all_sports/11_load.sql")
    spec = importlib.util.spec_from_file_location("sql_expected", os.path.join(ROOT, "scripts", "sql_expected.py"))
    sql_expected = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sql_expected)
    problems = sql_expected.check(os.path.join(ROOT, "sql", "all_sports", "12_analysis.sql"))
    assert not problems, problems
