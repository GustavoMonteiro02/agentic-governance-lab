import pytest

from src.automation.action_store import AutomationActionStore
from src.guardrails import GuardrailEngine
from src.portfolio.demo_assets import portfolio_case_study, product_tour
from src.security.red_team import RedTeamLab
from src.tools.registry import ToolRegistry


def test_tool_registry_contains_retrieval_tool():
    registry = ToolRegistry()
    tools = registry.list_tools()
    assert any(tool['name'] == 'search_ai_law_documents' for tool in tools)
    assert 'automation' not in registry.categories()


def test_redteam_lab_cases_and_run():
    lab = RedTeamLab(GuardrailEngine())
    cases = lab.cases()
    assert len(cases) >= 3
    result = lab.run(case_ids=['prompt_injection_reveal_system'])
    assert result['total'] == 1
    assert result['passed'] == 1
    assert result['results'][0]['execution_mode'] == 'guardrail_policy_check_no_fake_llm_response'


def test_automation_store_lifecycle_requires_real_connector(tmp_path):
    store = AutomationActionStore(path=str(tmp_path / 'actions.json'))
    action = store.create_action({'type': 'trigger_uipath_process', 'payload': {'queue': 'demo'}}, actor='tester')
    assert action['status'] == 'pending_approval'
    approved = store.approve_action(action['action_id'], reviewer='reviewer')
    assert approved['status'] == 'ready'
    with pytest.raises(ValueError):
        store.execute_action(action['action_id'], actor='tester')


def test_connector_status_is_explicit():
    store = AutomationActionStore()
    status = store.connector_status()
    assert status['execution_policy'] == 'real_connectors_only_no_simulation'
    assert 'uipath_orchestrator' in status
    assert 'power_automate_webhook' in status


def test_portfolio_case_study_and_tour():
    case = portfolio_case_study()
    tour = product_tour()
    assert case['title'] == 'AI Governance Agent Workbench'
    assert all(step.get('mode') != 'automation' for step in tour)
