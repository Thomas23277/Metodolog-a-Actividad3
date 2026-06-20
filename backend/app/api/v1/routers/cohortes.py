import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.cohorte import CohorteCreate, CohorteResponse, CohorteUpdate
from app.services.cohorte_service import CohorteService

router = APIRouter(
    prefix="/api/v1/admin/cohortes",
    tags=["cohortes"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("estructura:gestionar"),
    ],
)


@router.get("/", response_model=list[CohorteResponse])
async def list_cohortes(
    db: AsyncSession = Depends(get_db),
) -> list[CohorteResponse]:
    service = CohorteService(db)
    results = await service.list()
    return [CohorteResponse.model_validate(r) for r in results]


@router.get("/{id}", response_model=CohorteResponse)
async def get_cohorte(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> CohorteResponse:
    service = CohorteService(db)
    obj = await service.get(id)
    return CohorteResponse.model_validate(obj)


@router.post("/", response_model=CohorteResponse, status_code=201)
async def create_cohorte(
    body: CohorteCreate,
    db: AsyncSession = Depends(get_db),
) -> CohorteResponse:
    service = CohorteService(db)
    obj = await service.create(
        carrera_id=body.carrera_id,
        nombre=body.nombre,
        anio=body.anio,
        vig_desde=body.vig_desde,
        vig_hasta=body.vig_hasta,
        estado=body.estado,
    )
    await db.commit()
    return CohorteResponse.model_validate(obj)


@router.put("/{id}", response_model=CohorteResponse)
async def update_cohorte(
    id: uuid.UUID,
    body: CohorteUpdate,
    db: AsyncSession = Depends(get_db),
) -> CohorteResponse:
    service = CohorteService(db)
    obj = await service.update(
        id=id,
        carrera_id=body.carrera_id,
        nombre=body.nombre,
        anio=body.anio,
        vig_desde=body.vig_desde,
        vig_hasta=body.vig_hasta,
        estado=body.estado,
    )
    await db.commit()
    return CohorteResponse.model_validate(obj)


@router.delete("/{id}", status_code=204)
async def delete_cohorte(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    service = CohorteService(db)
    await service.delete(id)
    await db.commit()
