from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import DatabaseSession
from app.core.config import Settings, get_settings
from app.models.space import Space
from app.schemas.space import SpaceResponse
from app.services.spaces import to_space_response

router = APIRouter(prefix="/espacios", tags=["espacios"])


@router.get("", response_model=list[SpaceResponse])
def list_spaces(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[SpaceResponse]:
    spaces = db.scalars(select(Space).order_by(Space.proximity_order)).all()
    return [to_space_response(space, settings) for space in spaces]


@router.get("/{space_id}", response_model=SpaceResponse)
def get_space(
    space_id: int,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> SpaceResponse:
    space = db.get(Space, space_id)
    if space is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "espacio_no_encontrado", "message": "El espacio solicitado no existe"},
        )
    return to_space_response(space, settings)
