from pydantic import BaseModel


class UserListItem(BaseModel):
    id: str
    nombre: str
    correo: str
    rol: str
    activo: bool
