import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.materia import MateriaCreate, MateriaResponse, MateriaUpdate
from app.services.materia_service import MateriaService

router = APIRouter(
    prefix="/api/v1/admin/materias",
    tags=["materias"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("estructura:gestionar"),
    ],
)


@router.get("/", response_model=list[MateriaResponse])
async def list_materias(
    db: AsyncSession = Depends(get_db),
) -> list[MateriaResponse]:
    service = MateriaService(db)
    results = await service.list()
    return [MateriaResponse.model_validate(r) for r in results]


@router.get("/{id}", response_model=MateriaResponse)
async def get_materia(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> MateriaResponse:
    service = MateriaService(db)
    obj = await service.get(id)
    return MateriaResponse.model_validate(obj)


@router.post("/", response_model=MateriaResponse, status_code=201)
async def create_materia(
    body: MateriaCreate,
    db: AsyncSession = Depends(get_db),
) -> MateriaResponse:
    service = MateriaService(db)
    obj = await service.create(
        codigo=body.codigo,
        nombre=body.nombre,
        estado=body.estado,
    )
    await db.commit()
    return MateriaResponse.model_validate(obj)


@router.put("/{id}", response_model=MateriaResponse)
async def update_materia(
    id: uuid.UUID,
    body: MateriaUpdate,
    db: AsyncSession = Depends(get_db),
) -> MateriaResponse:
    service = MateriaService(db)
    obj = await service.update(
        id=id,
        codigo=body.codigo,
        nombre=body.nombre,
        estado=body.estado,
    )
    await db.commit()
    return MateriaResponse.model_validate(obj)


@router.delete("/{id}", status_code=204)
async def delete_materia(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    service = MateriaService(db)
    await service.delete(id)
    await db.commit()
