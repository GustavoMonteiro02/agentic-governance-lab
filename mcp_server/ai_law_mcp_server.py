"""Custom MCP server for the AI Governance Agent Workbench.

Run with:
    python -m mcp_server.ai_law_mcp_server

This exposes the project's AI-law tools through MCP so compatible agent hosts
can call them as standardized tools.
"""
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

from src.agent.tools import AgentToolRegistry, ClassifyAiSystemInput, SearchDocumentsInput
from src.rag.loaders import load_sources
from src.documents.upload_ingestion import load_uploaded_sources

mcp = FastMCP("ai-governance-agent-workbench")
registry = AgentToolRegistry()


@mcp.tool()
def search_ai_law_documents(
    query: str,
    top_k: int = 5,
    candidate_k: int = 25,
    retrieval_mode: str = "hybrid",
    source_id: Optional[str] = None,
    jurisdiction_code: Optional[str] = None,
    category: Optional[str] = None,
    topic: Optional[str] = None,
) -> Dict[str, Any]:
    """Search indexed AI law/governance documents using hybrid retrieval."""
    filters: Dict[str, Any] = {}
    if source_id:
        filters["source_id"] = source_id
    if jurisdiction_code:
        filters["jurisdiction_code"] = jurisdiction_code
    if category:
        filters["category"] = category
    if topic:
        filters["topic"] = topic

    return registry.search_documents(
        SearchDocumentsInput(
            query=query,
            top_k=top_k,
            candidate_k=candidate_k,
            retrieval_mode=retrieval_mode,
            filters=filters,
        )
    )


@mcp.tool()
def classify_ai_system_risk(system_description: str) -> Dict[str, Any]:
    """Rule-based pre-classification of an AI system before grounded analysis."""
    return registry.classify_ai_system(ClassifyAiSystemInput(system_description=system_description))


@mcp.tool()
def list_ai_governance_sources() -> List[Dict[str, Any]]:
    """List built-in and user-uploaded document sources and metadata."""
    sources = load_sources() + load_uploaded_sources()
    return [
        {
            "id": source.get("id"),
            "title": source.get("title"),
            "category": source.get("category"),
            "jurisdiction_code": source.get("jurisdiction_code"),
            "source_type": source.get("source_type"),
            "year": source.get("year"),
            "topics": source.get("topics", []),
        }
        for source in sources
    ]


if __name__ == "__main__":
    mcp.run()
