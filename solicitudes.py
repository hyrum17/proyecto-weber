"""
solicitudes.py - Registro persistente de solicitudes de asistencia (JSON).

Cada solicitud guarda: id único, alias (NO el nombre real), ciudad, país,
categoría, descripción breve, estado y fechas. Los datos se escriben en
``data/solicitudes.json`` y permanecen después de cerrar el programa.
Para proteger la privacidad se rechazan correos y números de teléfono.
No importa módulos de red (funciona sin Internet).
"""

import json
import os
import re
import time
import uuid
from datetime import datetime

import config
import utils
from errores import LocalHelpError


class ErrorAlmacenamiento(LocalHelpError):
    """No se pudo leer o escribir el archivo de solicitudes."""


ESTADO_INICIAL = "pendiente"
_AVISOS = []   # mensajes de recuperación que main.py muestra una sola vez


def consumir_avisos():
    """Devuelve (y vacía) los avisos pendientes, por ejemplo un archivo recuperado."""
    avisos = list(_AVISOS)
    _AVISOS.clear()
    return avisos


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------
def cargar():
    """Lee todas las solicitudes. Si el archivo no existe devuelve []. Si está dañado
    lo respalda con otro nombre, avisa y empieza con una lista vacía."""
    ruta = config.RUTA_SOLICITUDES
    if not os.path.exists(ruta):
        return []
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            contenido = archivo.read()
        if not contenido.strip():
            return []
        datos = json.loads(contenido)
        if not isinstance(datos, list):
            raise ValueError("formato inesperado")
        return [s for s in datos if isinstance(s, dict)]
    except ValueError:
        respaldo = f"{ruta}.danado-{int(time.time())}"
        try:
            os.replace(ruta, respaldo)
            _AVISOS.append("El archivo de solicitudes estaba dañado. Se guardó una copia "
                           f"como «{os.path.basename(respaldo)}» y se empezó uno nuevo.")
        except OSError:
            raise ErrorAlmacenamiento("El archivo de solicitudes está dañado y no se pudo "
                                      "respaldar.") from None
        return []
    except OSError:
        raise ErrorAlmacenamiento("No se pudo leer el archivo de solicitudes.") from None


def guardar(solicitudes):
    """Escribe la lista completa de forma segura (archivo temporal + reemplazo)."""
    ruta = config.RUTA_SOLICITUDES
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        temporal = ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(solicitudes, archivo, ensure_ascii=False, indent=2)
        os.replace(temporal, ruta)
    except OSError:
        raise ErrorAlmacenamiento("No se pudo guardar la solicitud en el disco.") from None


# ---------------------------------------------------------------------------
# Validaciones
# ---------------------------------------------------------------------------
_PATRON_CORREO = re.compile(r"\S+@\S+")
_PATRON_TELEFONO = re.compile(r"(?:\d[\s\-().]*){7,}")


def _rechazar_datos_personales(texto, campo):
    if _PATRON_CORREO.search(texto) or _PATRON_TELEFONO.search(texto):
        raise ValueError(f"No escribas correos ni teléfonos en «{campo}»: "
                         "LocalHelp no necesita datos personales.")


def validar_alias(texto):
    """Alias de 2 a 30 caracteres (no un nombre real, ni correo, ni teléfono)."""
    alias = " ".join(str(texto).split())
    if not alias:
        raise ValueError("El alias no puede estar vacío.")
    if not 2 <= len(alias) <= 30:
        raise ValueError("El alias debe tener entre 2 y 30 caracteres.")
    _rechazar_datos_personales(alias, "alias")
    return alias


def validar_descripcion(texto):
    """Descripción breve de 5 a 300 caracteres, sin correos ni teléfonos."""
    descripcion = " ".join(str(texto).split())
    if not descripcion:
        raise ValueError("La descripción no puede estar vacía.")
    if not 5 <= len(descripcion) <= 300:
        raise ValueError("La descripción debe tener entre 5 y 300 caracteres.")
    _rechazar_datos_personales(descripcion, "descripción")
    return descripcion


def validar_estado(texto):
    """Devuelve un estado válido (pendiente, en proceso, completada, cancelada)."""
    t = utils.normalizar_texto(texto)
    for estado in config.ESTADOS:
        if t == utils.normalizar_texto(estado):
            return estado
    if t.isdigit() and 1 <= int(t) <= len(config.ESTADOS):
        return config.ESTADOS[int(t) - 1]
    raise ValueError("Estado no válido. Elige: " + ", ".join(config.ESTADOS) + ".")


# ---------------------------------------------------------------------------
# Operaciones
# ---------------------------------------------------------------------------
def generar_id(existentes):
    """Genera un identificador único con formato SOL-XXXXXXXX."""
    usados = {s.get("id") for s in existentes}
    while True:
        nuevo = "SOL-" + uuid.uuid4().hex[:8].upper()
        if nuevo not in usados:
            return nuevo


def _ahora():
    return datetime.now().isoformat(timespec="seconds")


def registrar(alias, ciudad, pais, categoria, descripcion):
    """Valida y guarda una nueva solicitud. Devuelve el registro creado.

    Lanza ValueError si algún dato no es válido y ErrorAlmacenamiento si falla el disco.
    """
    registro_nuevo = {
        "alias": validar_alias(alias),
        "ciudad": utils.validar_texto_lugar(ciudad, "ciudad"),
        "pais": utils.validar_texto_lugar(pais, "país"),
        "categoria": utils.resolver_categoria(categoria),
        "descripcion": validar_descripcion(descripcion),
        "estado": ESTADO_INICIAL,
    }
    solicitudes = cargar()
    ahora = _ahora()
    registro_nuevo = {"id": generar_id(solicitudes), **registro_nuevo,
                      "fecha_creacion": ahora, "fecha_actualizacion": ahora}
    solicitudes.append(registro_nuevo)
    guardar(solicitudes)
    return registro_nuevo


def listar(estado=None):
    """Devuelve todas las solicitudes (o solo las de un estado), de la más reciente a la más antigua."""
    todas = cargar()
    if estado is not None:
        estado = validar_estado(estado)
        todas = [s for s in todas if s.get("estado") == estado]
    return sorted(todas, key=lambda s: s.get("fecha_creacion", ""), reverse=True)


def pendientes():
    """Solicitudes con estado 'pendiente'."""
    return listar(ESTADO_INICIAL)


def buscar_por_id(identificador):
    """Devuelve la solicitud con ese id, o None."""
    clave = str(identificador).strip().upper()
    for solicitud in cargar():
        if solicitud.get("id") == clave:
            return solicitud
    return None


def cambiar_estado(identificador, nuevo_estado):
    """Cambia el estado de una solicitud y guarda. Devuelve la solicitud actualizada.

    Lanza ValueError si el id no existe o el estado no es válido.
    """
    estado = validar_estado(nuevo_estado)
    clave = str(identificador).strip().upper()
    solicitudes = cargar()
    for solicitud in solicitudes:
        if solicitud.get("id") == clave:
            solicitud["estado"] = estado
            solicitud["fecha_actualizacion"] = _ahora()
            guardar(solicitudes)
            return solicitud
    raise ValueError(f"No existe ninguna solicitud con el identificador «{clave}».")


def formatear_solicitud(s):
    """Texto de varias líneas con los datos de una solicitud."""
    return "\n".join([
        f"ID:          {s.get('id', '?')}",
        f"Alias:       {s.get('alias', '?')}",
        f"Lugar:       {s.get('ciudad', '?')}, {s.get('pais', '?')}",
        f"Categoría:   {s.get('categoria', '?')}",
        f"Necesidad:   {s.get('descripcion', '?')}",
        f"Estado:      {s.get('estado', '?')}",
        f"Creada:      {s.get('fecha_creacion', '?')}",
        f"Actualizada: {s.get('fecha_actualizacion', '?')}",
    ])
