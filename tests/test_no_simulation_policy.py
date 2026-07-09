from src.security.no_simulation import run_no_simulation_audit


def test_runtime_code_has_no_fake_execution_patterns():
    result = run_no_simulation_audit()
    assert result["status"] == "pass", result.get("findings")
