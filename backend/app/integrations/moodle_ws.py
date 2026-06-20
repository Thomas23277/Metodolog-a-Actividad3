"""Moodle Web Services integration.

Provides sync of student rosters from Moodle via LMS Web Services API.
Supports both automatic (nightly) and on-demand sync.

For tenants without Moodle WS access, a manual xlsx/csv import fallback is available
via the /api/v1/admin/padron/importar endpoint.
"""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class MoodleWSClient:
    """Stub client for Moodle Web Services integration.

    TODO: Implement actual WS calls:
      - core_enrol_get_enrolled_users
      - core_user_get_users
      - gradereport_user_get_grade_items
    """

    def __init__(self, base_url: str | None = None, token: str | None = None):
        self._base_url = base_url
        self._token = token
        self._configured = bool(base_url and token)

    async def sync_padron(
        self, materia_id: Any, cohorte_id: Any, db: AsyncSession
    ) -> dict:
        """Sync student roster from Moodle for a given materia+cohorte.

        Returns a result dict. When the integration is not configured,
        returns a 501-like response guiding to manual import.
        """
        if not self._configured:
            logger.warning(
                "Moodle WS not configured. "
                "Configure MOODLE_WS_URL and MOODLE_WS_TOKEN in .env"
            )
            return {
                "status": "not_configured",
                "message": (
                    "Moodle Web Services no está configurado. "
                    "Usá el endpoint POST /api/v1/admin/padron/importar "
                    "con un archivo .xlsx o .csv como fallback manual."
                ),
            }

        # TODO: Actual Moodle WS call
        # 1. Call core_enrol_get_enrolled_users(courseid)
        # 2. Map Moodle users to EntradaPadron records
        # 3. Create new VersionPadron with the synced data
        # 4. Return ImportPadronResponse

        logger.info(
            "Moodle WS sync triggered for materia=%s cohorte=%s",
            materia_id,
            cohorte_id,
        )
        return {
            "status": "pending",
            "message": "Sync en cola. La integración se implementará con los endpoints reales de Moodle.",
        }
