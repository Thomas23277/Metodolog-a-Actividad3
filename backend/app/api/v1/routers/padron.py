import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.padron import (
    EntradaPadronInput,
    ImportPadronResponse,
    VersionPadronDetail,
    VersionPadronResponse,
)
from app.services.padron_service import PadronService
from app.models.usuario import Usuario

router = APIRouter(
    prefix="/api/v1/admin/padron",
    tags=["padron"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("estructura:gestionar"),
    ],
)


@router.get("/versiones", response_model=list[VersionPadronResponse])
async def list_versiones(
    materia_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[VersionPadronResponse]:
    service = PadronService(db)
    return await service.list_versiones(materia_id, cohorte_id)


@router.get("/versiones/{id}", response_model=VersionPadronDetail)
async def get_version(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> VersionPadronDetail:
    service = PadronService(db)
    obj = await service.get_version(id)
    return VersionPadronDetail(
        id=obj.id,
        materia_id=obj.materia_id,
        cohorte_id=obj.cohorte_id,
        cargado_por=obj.cargado_por,
        cargado_at=obj.cargado_at,
        activa=obj.activa,
        entradas=[
            {
                "id": e.id,
                "usuario_id": e.usuario_id,
                "nombre": e.nombre,
                "apellidos": e.apellidos,
                "email": e.email,
                "comision": e.comision,
                "regional": e.regional,
            }
            for e in obj.entradas
        ],
    )


@router.post("/importar", response_model=ImportPadronResponse, status_code=201)
async def importar_padron(
    materia_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    entradas: list[EntradaPadronInput],
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
) -> ImportPadronResponse:
    """Import a new padron version (replaces current active version)."""
    service = PadronService(db)
    version = await service.importar_padron(
        materia_id=materia_id,
        cohorte_id=cohorte_id,
        cargado_por=current_user.id,
        entradas=entradas,
    )
    await db.commit()
    return ImportPadronResponse(
        version_id=version.id,
        total_importados=len(entradas),
        message="Padrón importado correctamente. Versión anterior desactivada.",
    )


@router.delete("/vaciar/{materia_id}", status_code=204)
async def vaciar_materia(
    materia_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """F1.5 — Delete all padron data for a materia."""
    service = PadronService(db)
    await service.vaciar_materia(materia_id)
    await db.commit()


@router.post("/sync-moodle", status_code=202)
async def sync_moodle(
    materia_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Trigger Moodle Web Services sync (on-demand)."""
    from app.integrations.moodle_ws import MoodleWSClient

    client = MoodleWSClient()
    result = await client.sync_padron(materia_id, cohorte_id, db)
    return result
