from typing import Any, Dict, List, Optional


class ToolRegistry:
    """MCP/tool governance registry.

    Exposes tool metadata, risk level and approval requirements so the app can
    demonstrate safe tool exposure instead of hidden function calls.
    """

    def __init__(self) -> None:
        self._tools = self._default_tools()

    def list_tools(self, category: Optional[str] = None, enabled_only: bool = False) -> List[Dict[str, Any]]:
        tools = list(self._tools)
        if category:
            tools = [tool for tool in tools if tool.get("category") == category]
        if enabled_only:
            tools = [tool for tool in tools if tool.get("enabled")]
        return tools

    def get_tool(self, name: str) -> Optional[Dict[str, Any]]:
        for tool in self._tools:
            if tool.get("name") == name:
                return tool
        return None

    def categories(self) -> List[str]:
        return sorted({str(tool.get("category")) for tool in self._tools})

    def _default_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "search_ai_law_documents",
                "category": "retrieval",
                "description": "Search AI law, governance and risk-management documents in Qdrant.",
                "risk_level": "low",
                "requires_approval": False,
                "enabled": True,
                "protocol": "internal + MCP-ready",
                "input_schema": {"query": "string", "filters": "object", "top_k": "integer"},
                "output_schema": {"answer": "string", "sources": "array", "retrieval_strategy": "object"},
            },
            {
                "name": "classify_ai_system_risk",
                "category": "analysis",
                "description": "Classify a described AI system into a governance risk profile.",
                "risk_level": "medium",
                "requires_approval": False,
                "enabled": True,
                "protocol": "internal + MCP-ready",
                "input_schema": {"system_description": "string"},
                "output_schema": {"risk_level": "string", "confidence": "number", "reasons": "array"},
            },
            {
                "name": "generate_ai_governance_report",
                "category": "reporting",
                "description": "Generate an evidence-backed governance report from an agent assessment.",
                "risk_level": "medium",
                "requires_approval": True,
                "enabled": True,
                "protocol": "internal",
                "input_schema": {"assessment": "object", "sources": "array", "format": "string"},
                "output_schema": {"report_id": "string", "download_url": "string"},
            },
            {
                "name": "create_human_review",
                "category": "workflow",
                "description": "Create a human review task for compliance/governance decisioning.",
                "risk_level": "medium",
                "requires_approval": False,
                "enabled": True,
                "protocol": "internal",
                "input_schema": {"trace_id": "string", "risk_level": "string", "notes": "string"},
                "output_schema": {"review_id": "string", "status": "string"},
            },
            {
                "name": "create_automation_action",
                "category": "automation",
                "description": "Create an approval-based RPA/automation action.",
                "risk_level": "high",
                "requires_approval": True,
                "enabled": True,
                "protocol": "internal + integration-ready",
                "input_schema": {"type": "string", "payload": "object", "requires_approval": "boolean"},
                "output_schema": {"action_id": "string", "status": "string"},
            },
            {
                "name": "trigger_uipath_orchestrator_process",
                "category": "automation",
                "description": "Placeholder for a real UiPath Orchestrator process trigger after approval.",
                "risk_level": "high",
                "requires_approval": True,
                "enabled": False,
                "protocol": "external connector planned",
                "input_schema": {"process_key": "string", "queue_item": "object"},
                "output_schema": {"job_id": "string", "status": "string"},
            },
        ]
