import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.carrera import CarreraCreate, CarreraResponse, CarreraUpdate
from app.services.carrera_service import CarreraService

router = APIRouter(
    prefix="/api/v1/admin/carreras",
    tags=["carreras"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("estructura:gestionar"),
    ],
)


@router.get("/", response_model=list[CarreraResponse])
async def list_carreras(
    db: AsyncSession = Depends(get_db),
) -> list[CarreraResponse]:
    service = CarreraService(db)
    results = await service.list()
    return [CarreraResponse.model_validate(r) for r in results]


@router.get("/{id}", response_model=CarreraResponse)
async def get_carrera(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> CarreraResponse:
    service = CarreraService(db)
    obj = await service.get(id)
    return CarreraResponse.model_validate(obj)


@router.post("/", response_model=CarreraResponse, status_code=201)
async def create_carrera(
    body: CarreraCreate,
    db: AsyncSession = Depends(get_db),
) -> CarreraResponse:
    service = CarreraService(db)
    obj = await service.create(
        codigo=body.codigo,
        nombre=body.nombre,
        estado=body.estado,
    )
    await db.commit()
    return CarreraResponse.model_validate(obj)


@router.put("/{id}", response_model=CarreraResponse)
async def update_carrera(
    id: uuid.UUID,
    body: CarreraUpdate,
    db: AsyncSession = Depends(get_db),
) -> CarreraResponse:
    service = CarreraService(db)
    obj = await service.update(
        id=id,
        codigo=body.codigo,
        nombre=body.nombre,
        estado=body.estado,
    )
    await db.commit()
    return CarreraResponse.model_validate(obj)


@router.delete("/{id}", status_code=204)
async def delete_carrera(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    service = CarreraService(db)
    await service.delete(id)
    await db.commit()
