import re
from typing import Any, Dict, List


class GroundednessChecker:
    """Lightweight citation/grounding verifier.

    This is deliberately transparent rather than magical. It does not claim to
    prove legal correctness; it checks whether the answer is using retrieved
    source labels and whether factual-looking claims have citation support.
    """

    CLAIM_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+-\s+")
    SOURCE_RE = re.compile(r"\[S\d+\]")

    def check(self, answer: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        source_labels = {f"[{source.get('label')}]" for source in sources if source.get("label")}
        claims = self._extract_claims(answer)
        cited_claims = [claim for claim in claims if self.SOURCE_RE.search(claim)]
        uncited_claims = [claim for claim in claims if claim not in cited_claims]
        used_labels = sorted(set(self.SOURCE_RE.findall(answer or "")))
        unknown_labels = [label for label in used_labels if label not in source_labels]
        support_score = 1.0 if not claims else len(cited_claims) / len(claims)
        warnings: List[str] = []
        if sources and support_score < 0.5:
            warnings.append("Many factual claims do not include source labels like [S1].")
        if not sources:
            warnings.append("No retrieved sources were available for grounding.")
        if unknown_labels:
            warnings.append(f"Answer cites labels not returned by retrieval: {', '.join(unknown_labels)}")
        if sources and not used_labels:
            warnings.append("Sources were retrieved, but the answer did not cite them explicitly.")
        return {
            "total_claims": len(claims),
            "cited_claims": len(cited_claims),
            "uncited_claims": len(uncited_claims),
            "support_score": round(support_score, 3),
            "used_source_labels": used_labels,
            "available_source_labels": sorted(source_labels),
            "unknown_source_labels": unknown_labels,
            "warnings": warnings,
            "sample_uncited_claims": uncited_claims[:5],
            "status": "pass" if not warnings else "warning",
        }

    def _extract_claims(self, answer: str) -> List[str]:
        raw_parts = [part.strip(" -\n\t") for part in self.CLAIM_SPLIT_RE.split(answer or "")]
        claims: List[str] = []
        skip_starts = ("#", "this is informational", "not legal advice")
        for part in raw_parts:
            if len(part) < 35:
                continue
            lowered = part.lower()
            if lowered.startswith(skip_starts):
                continue
            if lowered in {"sources used", "missing information", "recommended next steps"}:
                continue
            claims.append(part[:700])
        return claims
