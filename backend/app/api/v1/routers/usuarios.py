import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, resolve_tenant_id
from app.core.permissions import require_permission
from app.schemas.usuario import (
    UsuarioCreate,
    UsuarioListResponse,
    UsuarioResponse,
    UsuarioUpdate,
)
from app.services.usuario_service import UsuarioService

router = APIRouter(
    prefix="/api/v1/admin/usuarios",
    tags=["usuarios"],
    dependencies=[
        Depends(resolve_tenant_id),
        require_permission("usuarios:gestionar"),
    ],
)


@router.get("/", response_model=list[UsuarioListResponse])
async def list_usuarios(
    db: AsyncSession = Depends(get_db),
) -> list[UsuarioListResponse]:
    service = UsuarioService(db)
    results = await service.list()
    return [UsuarioListResponse.model_validate(r) for r in results]


@router.get("/{id}", response_model=UsuarioResponse)
async def get_usuario(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> UsuarioResponse:
    service = UsuarioService(db)
    obj = await service.get(id)
    return UsuarioResponse.model_validate(obj)


@router.post("/", response_model=UsuarioResponse, status_code=201)
async def create_usuario(
    body: UsuarioCreate,
    db: AsyncSession = Depends(get_db),
) -> UsuarioResponse:
    service = UsuarioService(db)
    data = body.model_dump(exclude={"password"})
    obj = await service.create(password=body.password, **data)
    await db.commit()
    return UsuarioResponse.model_validate(obj)


@router.put("/{id}", response_model=UsuarioResponse)
async def update_usuario(
    id: uuid.UUID,
    body: UsuarioUpdate,
    db: AsyncSession = Depends(get_db),
) -> UsuarioResponse:
    service = UsuarioService(db)
    data = body.model_dump(exclude_none=True)
    obj = await service.update(id=id, **data)
    await db.commit()
    return UsuarioResponse.model_validate(obj)


@router.delete("/{id}", status_code=204)
async def delete_usuario(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    service = UsuarioService(db)
    await service.delete(id)
    await db.commit()
