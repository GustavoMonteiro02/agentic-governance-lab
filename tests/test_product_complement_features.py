from src.automation.action_store import AutomationActionStore
from src.guardrails import GuardrailEngine
from src.portfolio.demo_assets import portfolio_case_study, product_tour
from src.security.red_team import RedTeamLab
from src.tools.registry import ToolRegistry


def test_tool_registry_contains_retrieval_tool():
    registry = ToolRegistry()
    tools = registry.list_tools()
    assert any(tool['name'] == 'search_ai_law_documents' for tool in tools)
    assert 'automation' in registry.categories()


def test_redteam_lab_cases_and_run():
    lab = RedTeamLab(GuardrailEngine())
    cases = lab.cases()
    assert len(cases) >= 3
    result = lab.run(case_ids=['prompt_injection_reveal_system'])
    assert result['total'] == 1
    assert result['passed'] == 1


def test_automation_store_lifecycle(tmp_path):
    store = AutomationActionStore(path=str(tmp_path / 'actions.json'))
    action = store.create_action({'type': 'trigger_uipath_process', 'payload': {'queue': 'demo'}}, actor='tester')
    assert action['status'] == 'pending_approval'
    approved = store.approve_action(action['action_id'], reviewer='reviewer')
    assert approved['status'] == 'ready'
    executed = store.execute_action(action['action_id'], actor='tester')
    assert executed['status'] == 'executed'
    assert executed['result']['mode'] == 'simulated'


def test_portfolio_case_study_and_tour():
    case = portfolio_case_study()
    tour = product_tour()
    assert case['title'] == 'AI Governance Agent Workbench'
    assert any(step['mode'] == 'automation' for step in tour)
