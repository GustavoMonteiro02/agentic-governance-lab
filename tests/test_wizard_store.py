from src.wizard.assessment_wizard import AssessmentWizardStore


def test_wizard_store_lifecycle(tmp_path):
    store = AssessmentWizardStore(base_dir=str(tmp_path / "wizard"))
    session = store.create_session({"name": "Recruitment AI", "question": "Assess risk", "jurisdiction_code": "EU"})
    assert session["current_step"] == "profile"
    assert session["profile"]["name"] == "Recruitment AI"
    assert store.build_filters(session) == {"jurisdiction_code": "EU"}

    updated = store.attach_analysis(session["session_id"], {"trace_id": "trace-1", "sources": [{"label": "S1"}], "assessment": {"risk_level": "high"}})
    assert updated["current_step"] == "evidence"
    assert "analysis" in updated["completed_steps"]

    reviewed = store.attach_review(session["session_id"], {"review_id": "review-1", "status": "pending_review"})
    assert reviewed["current_step"] == "report"

    reported = store.attach_report(session["session_id"], {"report_id": "report-1", "format": "md"})
    assert reported["current_step"] == "complete"

    final = store.finalize(session["session_id"])
    assert final["status"] == "completed"
