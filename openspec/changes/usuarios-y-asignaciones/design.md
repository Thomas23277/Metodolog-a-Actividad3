## Context

C-03 creó `User` con lo mínimo para auth (email, password_hash, totp_secret). C-07 lo expande al modelo completo de identidad. El `User` actual tiene `nombre`, `apellido` — el nuevo `Usuario` agrega PII, legajo, banco. La tabla se llama `usuarios` (plural, consistente con carreras/cohortes/materias).

## Goals / Non-Goals

**Goals:**
- Modelo `Usuario` con PII cifrada y todos los campos del dominio
- Modelo `Asignacion` con FK a Usuario, Materia, Carrera, Cohorte, responsable
- ABM usuarios con guard `usuarios:gestionar`
- CRUD asignaciones con guard `equipos:asignar`
- PII no expuesta en logs ni serialización por defecto
- Validación de vigencia: asignación vencida = sin permisos
- Migración 006

**Non-Goals:**
- Dictado (instancia materia×carrera×cohorte) — va en change posterior (ADR-006)
- Frontend — C-24
- Impersonación — C-08

## Decisions

### D1 — Usuario reemplaza a User

```python
class Usuario(EntityMixin):
    __tablename__ = "usuarios"
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    apellido: Mapped[str] = mapped_column(String(255), nullable=False)
    dni: Mapped[str | None] = mapped_column(String(255), nullable=True)  # cifrado
    cuil: Mapped[str | None] = mapped_column(String(255), nullable=True)  # cifrado
    cbu: Mapped[str | None] = mapped_column(String(255), nullable=True)  # cifrado
    alias_cbu: Mapped[str | None] = mapped_column(String(255), nullable=True)  # cifrado
    banco: Mapped[str | None] = mapped_column(String(255), nullable=True)
    regional: Mapped[str | None] = mapped_column(String(255), nullable=True)
    legajo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    legajo_profesional: Mapped[str | None] = mapped_column(String(255), nullable=True)
    facturador: Mapped[bool] = mapped_column(Boolean, default=False)
    estado: Mapped[str] = mapped_column(String(20), default="activo")
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_usuario_tenant_email"),)
```

### D2 — PII cifrada en getters

El `Cipher` existente (`app/core/security.py`) cifra/descifra. Se usa en getters de servicio, no en el modelo. Los campos en DB están cifrados, el servicio descifra al leer para respuesta.

### D3 — Asignacion con FK opcionales

```python
class Asignacion(EntityMixin):
    __tablename__ = "asignaciones"
    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id"))
    rol: Mapped[str] = mapped_column(String(50))
    materia_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("materias.id"), nullable=True)
    carrera_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("carreras.id"), nullable=True)
    cohorte_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("cohortes.id"), nullable=True)
    comisiones: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    responsable_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    desde: Mapped[date] = mapped_column(Date)
    hasta: Mapped[date | None] = mapped_column(Date, nullable=True)
```

### D4 — AsignaciónService valida vigencia

```python
async def user_has_active_assignment(usuario_id, rol=None, materia_id=None) -> bool:
    hoy = date.today()
    # WHERE desde <= hoy AND (hasta IS NULL OR hasta >= hoy)
```

## Risks / Trade-offs

- BREAKING: renombrar `User` → `Usuario` requiere migración de datos y actualizar referencias en auth_service, dependencies, tests.
- PII cifrada: si se pierde la ENCRYPTION_KEY, los datos son irrecuperables.
- FK a materia/carrera/cohorte son opcionales pero requieren que esas tablas existan (C-06 ya las creó).

## Migration Strategy

1. Crear tabla `usuarios` (nueva, completa)
2. Migrar datos de `users` → `usuarios` (copy con cifrado de PII donde corresponda)
3. Drop tabla `users`
4. Crear tabla `asignaciones`
5. Actualizar FK referencias
