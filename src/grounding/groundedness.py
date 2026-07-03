import re
from typing import Any, Dict, List, Set


class GroundednessChecker:
    """Citation and claim-level grounding verifier.

    This checker is intentionally transparent. It does not prove legal truth;
    it checks whether answer claims cite returned source labels and whether the
    wording has lexical support in the retrieved evidence. This is useful for
    RAG debugging and interview explanations.
    """

    CLAIM_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+-\s+|\n+\d+\.\s+")
    SOURCE_RE = re.compile(r"\[S\d+\]")
    TOKEN_RE = re.compile(r"[a-zA-Z0-9]{3,}")
    STOPWORDS = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "what", "when", "where", "which", "under", "about", "does", "into", "have",
        "has", "had", "can", "could", "should", "would", "shall", "will", "may", "not",
        "source", "sources", "based", "indexed", "documents", "information",
    }

    def check(self, answer: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        source_by_label = {f"[{source.get('label')}]":[source] for source in sources if source.get("label")}
        source_labels = set(source_by_label.keys())
        evidence_text_by_label = {
            f"[{source.get('label')}]": " ".join([str(source.get("title") or ""), str(source.get("preview") or ""), str(source.get("citation") or "")])
            for source in sources if source.get("label")
        }

        claims = self._extract_claims(answer)
        verifications = [self._verify_claim(claim, source_labels, evidence_text_by_label) for claim in claims]
        cited_claims = [item for item in verifications if item["citations"]]
        unsupported = [item for item in verifications if item["status"] in {"unsupported", "weak_support"}]
        used_labels = sorted(set(self.SOURCE_RE.findall(answer or "")))
        unknown_labels = [label for label in used_labels if label not in source_labels]
        supported_count = len([item for item in verifications if item["status"] == "supported"])
        support_score = 1.0 if not claims else supported_count / len(claims)

        warnings: List[str] = []
        if sources and support_score < 0.5:
            warnings.append("Many claims are weakly supported or unsupported by retrieved evidence.")
        if not sources:
            warnings.append("No retrieved sources were available for grounding.")
        if unknown_labels:
            warnings.append(f"Answer cites labels not returned by retrieval: {', '.join(unknown_labels)}")
        if sources and not used_labels:
            warnings.append("Sources were retrieved, but the answer did not cite them explicitly.")
        if unsupported:
            warnings.append(f"{len(unsupported)} claim(s) may need additional citation or human review.")

        return {
            "total_claims": len(claims),
            "cited_claims": len(cited_claims),
            "supported_claims": supported_count,
            "unsupported_claims": len(unsupported),
            "support_score": round(support_score, 3),
            "used_source_labels": used_labels,
            "available_source_labels": sorted(source_labels),
            "unknown_source_labels": unknown_labels,
            "warnings": warnings,
            "sample_uncited_claims": [item["claim"] for item in verifications if not item["citations"]][:5],
            "claim_verifications": verifications[:30],
            "status": "pass" if not warnings else "warning",
        }

    def _verify_claim(self, claim: str, source_labels: Set[str], evidence_text_by_label: Dict[str, str]) -> Dict[str, Any]:
        citations = sorted(set(self.SOURCE_RE.findall(claim)))
        unknown = [label for label in citations if label not in source_labels]
        claim_terms = self._tokens(claim)
        evidence_matches: List[Dict[str, Any]] = []

        labels_to_check = [label for label in citations if label in evidence_text_by_label] or list(evidence_text_by_label.keys())
        for label in labels_to_check:
            evidence_terms = self._tokens(evidence_text_by_label.get(label, ""))
            overlap = sorted(claim_terms & evidence_terms)
            overlap_ratio = 0.0 if not claim_terms else len(overlap) / max(1, len(claim_terms))
            if overlap_ratio > 0:
                evidence_matches.append({"label": label, "overlap_ratio": round(overlap_ratio, 3), "matched_terms": overlap[:12]})

        evidence_matches.sort(key=lambda item: item["overlap_ratio"], reverse=True)
        best = evidence_matches[0]["overlap_ratio"] if evidence_matches else 0.0

        if unknown:
            status = "unknown_citation"
        elif citations and best >= 0.18:
            status = "supported"
        elif citations:
            status = "weak_support"
        elif best >= 0.25:
            status = "support_without_explicit_citation"
        else:
            status = "unsupported"

        return {
            "claim": claim,
            "citations": citations,
            "unknown_citations": unknown,
            "status": status,
            "best_overlap": round(best, 3),
            "evidence_matches": evidence_matches[:3],
        }

    def _extract_claims(self, answer: str) -> List[str]:
        raw_parts = [part.strip(" -\n\t") for part in self.CLAIM_SPLIT_RE.split(answer or "")]
        claims: List[str] = []
        skip_starts = ("#", "this is informational", "not legal advice", "based on")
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

    def _tokens(self, text: str) -> Set[str]:
        return {term.lower() for term in self.TOKEN_RE.findall(text or "") if term.lower() not in self.STOPWORDS}
