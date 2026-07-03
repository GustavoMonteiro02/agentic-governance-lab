from typing import Any, Dict

from src.audit.audit_logger import AuditLogger
from src.observability.performance import PerformanceAnalytics
from src.observability.tracing import TraceLogger
from src.projects.project_store import ProjectStore
from src.reports.report_generator import ReportGenerator
from src.reviews.review_store import ReviewStore
from src.rag.pipeline import RagPipeline
from src.evaluation.runner import list_evaluation_runs


class DashboardSummary:
    def __init__(
        self,
        rag_pipeline: RagPipeline,
        trace_logger: TraceLogger,
        project_store: ProjectStore,
        review_store: ReviewStore,
        report_generator: ReportGenerator,
        audit_logger: AuditLogger,
    ) -> None:
        self.rag_pipeline = rag_pipeline
        self.trace_logger = trace_logger
        self.project_store = project_store
        self.review_store = review_store
        self.report_generator = report_generator
        self.audit_logger = audit_logger
        self.performance = PerformanceAnalytics(trace_logger)

    def build(self) -> Dict[str, Any]:
        try:
            chunk_count = self.rag_pipeline.store.count_chunks()
        except Exception:
            chunk_count = 0
        projects = self.project_store.list_projects(limit=500)
        reviews = self.review_store.list_reviews(limit=500)
        reports = self.report_generator.list_reports(limit=500)
        traces = self.trace_logger.list_traces(limit=10)
        evals = list_evaluation_runs(limit=5)
        pending_reviews = [r for r in reviews if r.get("status") in {"pending_review", "needs_changes"}]
        high_risk_projects = [p for p in projects if "high" in str(p).lower()]
        perf = self.performance.summary(limit=200)
        audit_summary = self.audit_logger.summary()
        latest_eval = evals[0] if evals else None
        return {
            "cards": {
                "indexed_chunks": chunk_count,
                "projects": len(projects),
                "pending_reviews": len(pending_reviews),
                "reports": len(reports),
                "recent_traces": len(traces),
                "high_risk_signals": len(high_risk_projects),
                "average_latency_ms": perf.get("average_duration_ms"),
                "latest_eval_pass_rate": (latest_eval or {}).get("summary", {}).get("pass_rate") if latest_eval else None,
            },
            "latest_traces": traces[:6],
            "pending_reviews": pending_reviews[:6],
            "recent_reports": reports[:6],
            "recent_evaluations": evals[:5],
            "audit_summary": audit_summary,
            "recommended_demo_flow": [
                "Open Evidence Explorer and inspect indexed source chunks.",
                "Run a RAG query with citations and claim verification.",
                "Create or analyze an AI System Project.",
                "Generate a report and send it to human review.",
                "Open Traces/Performance to show observability.",
                "Run an Experiment Lab comparison to justify retrieval settings.",
            ],
        }
