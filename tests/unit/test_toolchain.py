from quantfin.diagnostics import check_duckdb, check_packages, check_python


def test_python_version():
    assert check_python().status == "PASS"


def test_core_packages_installed():
    result = check_packages()
    assert result.status == "PASS", result.detail


def test_duckdb_in_memory_query():
    result = check_duckdb()
    assert result.status == "PASS", result.detail
