"""Rutas REST de gestión de usuarios."""
import re
from typing import Literal

from fastapi import APIRouter, status

from ..models.usuarios import Rol, UsuarioActualizar, UsuarioCrear, UsuarioRespuesta
from ..services import crud
from ..services.busqueda_usuarios import campos_busqueda, normalizar_rut, normalizar_texto
from ..services.reglas import validar_usuario
from .comunes import IdRuta, Limit, NombreBusqueda, Skip

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])
COLECCION = "usuarios"
CampoBusqueda = Literal["nombre", "correo", "rut"]
FORMATO_RUT = re.compile(r"[\d.kK\s-]+")


def filtros_listado(
    activo: bool | None,
    rol: Rol | None,
    buscar: NombreBusqueda | None,
    campo_busqueda: CampoBusqueda | None = None,
    nombre: NombreBusqueda | None = None,
    apellido: NombreBusqueda | None = None,
    correo: NombreBusqueda | None = None,
    rut_usuario: NombreBusqueda | None = None,
) -> dict:
    condiciones = []
    if buscar:
        texto = normalizar_texto(buscar)
        rut = normalizar_rut(buscar)

        if campo_busqueda == "nombre":
            campos = (
                ("nombre_completo_busqueda", texto),
            ) if " " in texto else (
                ("nombre_busqueda", texto),
                ("apellido_busqueda", texto),
                ("nombre_completo_busqueda", texto),
            )
            condiciones = [
                {campo: {"$regex": f"^{re.escape(prefijo)}"}}
                for campo, prefijo in campos if prefijo
            ]
        elif campo_busqueda == "correo":
            condiciones = ([{"correo_busqueda": {"$regex": f"^{re.escape(texto)}"}}]
                           if texto else [])
        elif campo_busqueda == "rut":
            condiciones = ([{"rut_busqueda": {"$regex": f"^{re.escape(rut)}"}}]
                           if rut else [])
        else:
            if texto:
                campos = (
                    ("nombre_completo_busqueda", texto),
                    ("nombre_busqueda", texto),
                    ("apellido_busqueda", texto),
                    ("correo_busqueda", texto),
                )
                condiciones.extend(
                    {campo: {"$regex": f"^{re.escape(prefijo)}"}}
                    for campo, prefijo in campos
                )
            # Solo buscar por RUT si la entrada completa tiene formato compatible.
            # Así "abc17" no se reduce a "17" y termina encontrando RUT ajenos.
            if rut and FORMATO_RUT.fullmatch(buscar):
                condiciones.append({"rut_busqueda": {"$regex": f"^{re.escape(rut)}"}})
        if not condiciones:
            condiciones = [{"_id": {"$exists": False}}]

    filtros = {"activo": activo, "rol": rol}
    if buscar:
        filtros["$or"] = condiciones
    for campo, valor in (("nombre", nombre), ("apellido", apellido), ("correo", correo)):
        if valor:
            clave = "nombre_completo_busqueda" if campo == "nombre" else f"{campo}_busqueda"
            filtros[clave] = {"$regex": "^" + re.escape(normalizar_texto(valor))}
    if rut_usuario:
        prefijo = normalizar_rut(rut_usuario)
        if prefijo and FORMATO_RUT.fullmatch(rut_usuario):
            filtros["rut_busqueda"] = {"$regex": "^" + re.escape(prefijo)}
        else:
            filtros["_id"] = {"$exists": False}
    return filtros


@router.get("", response_model=list[UsuarioRespuesta])
def listar(
    skip: Skip = 0,
    limit: Limit = 50,
    activo: bool | None = None,
    rol: Rol | None = None,
    buscar: NombreBusqueda | None = None,
    campo_busqueda: CampoBusqueda | None = None,
    nombre: NombreBusqueda | None = None,
    apellido: NombreBusqueda | None = None,
    correo: NombreBusqueda | None = None,
    rut: NombreBusqueda | None = None,
):
    filtros = filtros_listado(activo, rol, buscar, campo_busqueda, nombre, apellido, correo, rut)
    return crud.listar(COLECCION, filtros, skip, limit)


@router.get("/conteo")
def contar(
    activo: bool | None = None,
    rol: Rol | None = None,
    buscar: NombreBusqueda | None = None,
    campo_busqueda: CampoBusqueda | None = None,
    nombre: NombreBusqueda | None = None,
    apellido: NombreBusqueda | None = None,
    correo: NombreBusqueda | None = None,
    rut: NombreBusqueda | None = None,
) -> dict:
    filtros = filtros_listado(activo, rol, buscar, campo_busqueda, nombre, apellido, correo, rut)
    return {"total": crud.contar(COLECCION, filtros)}


@router.get("/{id}", response_model=UsuarioRespuesta)
def obtener(id: IdRuta):
    return crud.obtener(COLECCION, id)


@router.post("", response_model=UsuarioRespuesta, status_code=status.HTTP_201_CREATED)
def crear(usuario: UsuarioCrear):
    campos = usuario.model_dump()
    campos.update(campos_busqueda(campos))
    return crud.crear(COLECCION, campos, validar_usuario)


@router.put("/{id}", response_model=UsuarioRespuesta)
def actualizar(id: IdRuta, usuario: UsuarioActualizar):
    return crud.actualizar(
        COLECCION,
        id,
        usuario.model_dump(exclude_unset=True),
        validar=lambda campos: validar_usuario(campos, id_excluir=id),
        preparar=lambda anterior, cambios: {
            **cambios,
            **campos_busqueda({**anterior, **cambios}),
        },
    )


