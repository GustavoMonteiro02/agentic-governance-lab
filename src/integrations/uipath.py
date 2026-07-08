import os
from typing import Any, Dict, Optional

import requests


class UiPathOrchestratorConnector:
    """Real UiPath Orchestrator connector using OAuth/client credentials.

    Required environment variables for UiPath Automation Cloud:
    - UIPATH_BASE_URL, e.g. https://cloud.uipath.com/{org}/{tenant}/orchestrator_
    - UIPATH_AUTH_URL, e.g. https://cloud.uipath.com/identity_/connect/token
    - UIPATH_CLIENT_ID
    - UIPATH_CLIENT_SECRET
    - UIPATH_FOLDER_ID

    Optional:
    - UIPATH_SCOPE, defaults to OR.Jobs OR.Folders OR.Robots OR.Queues

    This connector does not simulate execution. If configuration is incomplete,
    execute() raises a clear error.
    """

    def __init__(self) -> None:
        self.base_url = os.getenv("UIPATH_BASE_URL", "").rstrip("/")
        self.auth_url = os.getenv("UIPATH_AUTH_URL", "")
        self.client_id = os.getenv("UIPATH_CLIENT_ID", "")
        self.client_secret = os.getenv("UIPATH_CLIENT_SECRET", "")
        self.folder_id = os.getenv("UIPATH_FOLDER_ID", "")
        self.scope = os.getenv("UIPATH_SCOPE", "OR.Jobs OR.Folders OR.Robots OR.Queues")
        self.timeout = int(os.getenv("UIPATH_TIMEOUT_SECONDS", "30"))
        self._token: Optional[str] = None

    def status(self) -> Dict[str, Any]:
        missing = [
            name for name, value in {
                "UIPATH_BASE_URL": self.base_url,
                "UIPATH_AUTH_URL": self.auth_url,
                "UIPATH_CLIENT_ID": self.client_id,
                "UIPATH_CLIENT_SECRET": self.client_secret,
                "UIPATH_FOLDER_ID": self.folder_id,
            }.items() if not value
        ]
        return {
            "connector": "uipath_orchestrator",
            "configured": not missing,
            "mode": "real_uipath_orchestrator" if not missing else "disabled_missing_configuration",
            "missing": missing,
            "base_url": self.base_url or None,
            "folder_id_configured": bool(self.folder_id),
        }

    def _ensure_configured(self) -> None:
        status = self.status()
        if not status["configured"]:
            raise RuntimeError("UiPath connector is not configured; missing: " + ", ".join(status["missing"]))

    def _access_token(self) -> str:
        self._ensure_configured()
        if self._token:
            return self._token
        response = requests.post(
            self.auth_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": self.scope,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        self._token = response.json()["access_token"]
        return self._token

    def list_releases(self) -> Dict[str, Any]:
        token = self._access_token()
        response = requests.get(
            f"{self.base_url}/odata/Releases",
            headers={"Authorization": f"Bearer {token}", "X-UIPATH-OrganizationUnitId": self.folder_id},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def start_job(self, release_key: str, input_arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        token = self._access_token()
        body = {
            "startInfo": {
                "ReleaseKey": release_key,
                "Strategy": "ModernJobsCount",
                "JobsCount": 1,
                "InputArguments": input_arguments or {},
            }
        }
        response = requests.post(
            f"{self.base_url}/odata/Jobs/UiPath.Server.Configuration.OData.StartJobs",
            json=body,
            headers={"Authorization": f"Bearer {token}", "X-UIPATH-OrganizationUnitId": self.folder_id},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        release_key = payload.get("release_key") or payload.get("ReleaseKey")
        if not release_key:
            raise ValueError("UiPath execution requires payload.release_key")
        result = self.start_job(release_key=release_key, input_arguments=payload.get("input_arguments") or {})
        return {
            "mode": "real_uipath_orchestrator",
            "connector": "uipath_orchestrator",
            "external_reference": self._extract_job_reference(result),
            "response": result,
        }

    def _extract_job_reference(self, result: Dict[str, Any]) -> Optional[str]:
        value = result.get("value")
        if isinstance(value, list) and value:
            first = value[0]
            return str(first.get("Id") or first.get("Key") or first.get("JobKey") or "") or None
        return None
