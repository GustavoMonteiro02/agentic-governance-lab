import csv
import io
import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.db.database import database


class ReportGenerator:
    KIND = "report"

    """Generates business-friendly exports from agent assessments."""

    def __init__(self, base_dir: str = "data/reports") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_report(self, payload: Dict[str, Any], fmt: str = "md") -> Dict[str, Any]:
        fmt = (fmt or "md").lower()
        if fmt not in {"md", "json", "csv"}:
            raise ValueError("format must be one of: md, json, csv")
        report_id = str(uuid.uuid4())
        now = time.time()
        content, media_type, extension = self.render(payload, fmt)
        filename = f"ai_governance_report_{report_id}.{extension}"
        path = self.base_dir / filename
        path.write_text(content, encoding="utf-8")
        index = {
            "report_id": report_id,
            "format": fmt,
            "filename": filename,
            "path": str(path),
            "created_at": now,
            "updated_at": now,
            "project_id": payload.get("project_id"),
            "trace_id": payload.get("trace_id"),
            "title": payload.get("title") or "AI governance report",
            "media_type": media_type,
            "status": payload.get("status") or "draft",
            "quality_gate": payload.get("quality_gate"),
            "quality_gate_status": (payload.get("quality_gate") or {}).get("status"),
        }
        (self.base_dir / f"{report_id}.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            database.upsert_record(self.KIND, index, external_id=report_id)
        except Exception:
            pass
        return index

    def list_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            records = [item.get("payload") or {} for item in database.list_records(kind=self.KIND, limit=limit)]
            if records:
                return records
        except Exception:
            pass
        items: List[Dict[str, Any]] = []
        for path in sorted(self.base_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                items.append(json.loads(path.read_text(encoding="utf-8")))
            except Exception:
                continue
            if len(items) >= limit:
                break
        return items


    def get_report_index(self, report_id: str) -> Dict[str, Any]:
        try:
            row = database.get_record(report_id)
            if row and row.get("kind") == self.KIND:
                return row.get("payload") or {}
        except Exception:
            pass
        index_path = self.base_dir / f"{report_id}.json"
        if not index_path.exists():
            raise FileNotFoundError(report_id)
        return json.loads(index_path.read_text(encoding="utf-8"))

    def update_report_index(self, report_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        index = self.get_report_index(report_id)
        index.update(updates)
        index["updated_at"] = time.time()
        (self.base_dir / f"{report_id}.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            database.upsert_record(self.KIND, index, external_id=report_id)
        except Exception:
            pass
        return index

    def finalize_report(self, report_id: str, quality_gate: Dict[str, Any]) -> Dict[str, Any]:
        if not quality_gate.get("can_finalize"):
            raise ValueError("Report quality gate failed; cannot finalize.")
        return self.update_report_index(report_id, {"status": "finalized", "quality_gate": quality_gate, "quality_gate_status": quality_gate.get("status")})

    def get_report_file(self, report_id: str) -> Tuple[str, str, str]:
        index_path = self.base_dir / f"{report_id}.json"
        if not index_path.exists():
            raise FileNotFoundError(report_id)
        index = json.loads(index_path.read_text(encoding="utf-8"))
        path = Path(index["path"])
        if not path.exists():
            raise FileNotFoundError(str(path))
        return path.read_text(encoding="utf-8"), index.get("media_type", "text/plain"), index.get("filename", path.name)

    def render(self, payload: Dict[str, Any], fmt: str) -> Tuple[str, str, str]:
        if fmt == "json":
            return json.dumps(payload, ensure_ascii=False, indent=2), "application/json", "json"
        if fmt == "csv":
            return self._render_csv(payload), "text/csv", "csv"
        return self._render_markdown(payload), "text/markdown", "md"

    def _render_markdown(self, payload: Dict[str, Any]) -> str:
        assessment = payload.get("assessment") or {}
        human_review = payload.get("human_review") or {}
        sources = payload.get("sources") or []
        tool_calls = payload.get("tool_calls") or []
        grounding = payload.get("grounding") or {}
        obligations = assessment.get("obligations") or []
        missing = assessment.get("missing_information") or []
        steps = assessment.get("recommended_next_steps") or []
        lines = [
            f"# {payload.get('title') or 'AI Governance Assessment Report'}",
            "",
            f"Generated at: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Project ID: {payload.get('project_id') or 'n/a'}",
            f"Trace ID: {payload.get('trace_id') or 'n/a'}",
            "",
            "## Executive summary",
            assessment.get("system_summary") or payload.get("system_description") or "No summary available.",
            "",
            "## Risk classification",
            f"- Risk level: **{assessment.get('risk_level', 'unknown')}**",
            f"- Confidence: **{assessment.get('confidence', 'n/a')}**",
            f"- Human review: **{human_review.get('status', 'n/a')}**",
            "",
            "## Obligations and governance points",
        ]
        if obligations:
            for item in obligations:
                labels = ", ".join(item.get("source_labels") or [])
                lines.append(f"- **{item.get('title', 'Obligation')}** — {item.get('description', '')} {labels}")
        else:
            lines.append("- No obligations were extracted.")
        lines.extend(["", "## Missing information"])
        if missing:
            for item in missing:
                lines.append(f"- **{item.get('field', 'field')}** — {item.get('reason', '')}")
        else:
            lines.append("- None identified.")
        lines.extend(["", "## Recommended next steps"])
        if steps:
            for step in steps:
                lines.append(f"- {step}")
        else:
            lines.append("- Review the sources and add missing information.")
        lines.extend(["", "## Groundedness check"])
        lines.append(f"- Support score: {grounding.get('support_score', 'n/a')}")
        lines.append(f"- Cited claims: {grounding.get('cited_claims', 'n/a')}")
        lines.append(f"- Total claims: {grounding.get('total_claims', 'n/a')}")
        for warning in grounding.get("warnings", []) or []:
            lines.append(f"- Warning: {warning}")
        lines.extend(["", "## Sources"])
        if sources:
            for source in sources:
                citation = source.get('citation') or f"{source.get('title')} — {source.get('source_id')}"
                lines.append(f"- [{source.get('label')}] {citation} · score={source.get('hybrid_score', source.get('score', 'n/a'))}")
        else:
            lines.append("- No sources retrieved.")
        lines.extend(["", "## Tool calls"])
        if tool_calls:
            for tool in tool_calls:
                lines.append(f"- {tool.get('name')} — {tool.get('result_summary', '')}")
        else:
            lines.append("- No tool calls recorded.")
        lines.extend(["", "> Informational AI governance output. Not legal advice.", ""])
        return "\n".join(lines)

    def _render_csv(self, payload: Dict[str, Any]) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["section", "key", "value"])
        assessment = payload.get("assessment") or {}
        writer.writerow(["assessment", "risk_level", assessment.get("risk_level")])
        writer.writerow(["assessment", "confidence", assessment.get("confidence")])
        writer.writerow(["assessment", "summary", assessment.get("system_summary")])
        for item in assessment.get("obligations") or []:
            writer.writerow(["obligation", item.get("title"), item.get("description")])
        for source in payload.get("sources") or []:
            writer.writerow(["source", source.get("label"), f"{source.get('title')} ({source.get('source_id')})"])
        return output.getvalue()
