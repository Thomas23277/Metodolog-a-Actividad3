import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.asignacion import (
    AsignacionCreate,
    AsignacionResponse,
    AsignacionUpdate,
)
from app.services.asignacion_service import AsignacionService

router = APIRouter(
    prefix="/api/v1/admin/asignaciones",
    tags=["asignaciones"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("equipos:asignar"),
    ],
)


@router.get("/", response_model=list[AsignacionResponse])
async def list_asignaciones(
    db: AsyncSession = Depends(get_db),
) -> list[AsignacionResponse]:
    service = AsignacionService(db)
    results = await service.list()
    return [AsignacionResponse.model_validate(r) for r in results]


@router.get("/{id}", response_model=AsignacionResponse)
async def get_asignacion(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> AsignacionResponse:
    service = AsignacionService(db)
    obj = await service.get(id)
    return AsignacionResponse.model_validate(obj)


@router.post("/", response_model=AsignacionResponse, status_code=201)
async def create_asignacion(
    body: AsignacionCreate,
    db: AsyncSession = Depends(get_db),
) -> AsignacionResponse:
    service = AsignacionService(db)
    obj = await service.create(**body.model_dump())
    await db.commit()
    return AsignacionResponse.model_validate(obj)


@router.put("/{id}", response_model=AsignacionResponse)
async def update_asignacion(
    id: uuid.UUID,
    body: AsignacionUpdate,
    db: AsyncSession = Depends(get_db),
) -> AsignacionResponse:
    service = AsignacionService(db)
    data = body.model_dump(exclude_none=True)
    obj = await service.update(id=id, **data)
    await db.commit()
    return AsignacionResponse.model_validate(obj)


@router.delete("/{id}", status_code=204)
async def delete_asignacion(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    service = AsignacionService(db)
    await service.delete(id)
    await db.commit()
