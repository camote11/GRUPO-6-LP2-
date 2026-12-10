"""Cines por distrito de Lima desde OpenStreetMap (Overpass API). Módulo del Integrante 2.

Entrega `cines_df` con ClienteCines().obtener_cines_df():
    osm_id, nombre, operador, direccion, distrito, lat, lon, pantallas, web,
    fuente, fecha_extraccion, parametros

- Hereda de ClienteAPI (I1): timeout, reintentos, errores ErrorAPI y archivos _meta.json en datos/.
- Un distrito que falla NO tumba a los demás: los errores quedan en `cines_df.attrs["errores"]`.
- Sin claves. Respeta el servidor público: una consulta por distrito, con pausa.
- Datos © OpenStreetMap contributors (licencia ODbL).
"""
import json
import re
import time
from datetime import datetime, timezone

import pandas as pd

from src.config import RUTA_DATOS
from src.http_client import ClienteAPI, ErrorAPI

FUENTE = "OpenStreetMap/Overpass API"
ENDPOINTS = ("https://overpass-api.de/api", "https://overpass.kumi.systems/api")

# Caja geográfica aproximada de Lima Metropolitana: (sur, oeste, norte, este).
# Evita confundir homónimos de otras regiones y descarta coordenadas absurdas.
LIMA_BBOX = (-12.40, -77.20, -11.70, -76.60)
ADMIN_LEVEL = "8"   # distritos en OSM Perú (verificar en overpass-turbo.eu si un distrito sale vacío)

# Zona de estudio: Lima Metropolitana (provincia de Lima, 43 distritos). El programa trabaja con ella
# como unidad de estudio y la analiza distrito por distrito (muestra definida en DISTRITOS).
ZONA_ESTUDIO = "Lima Metropolitana"

# Distritos del estudio (muestra de Lima Metropolitana). osm_names: nombres con que figura el distrito en OSM.
# tipo_zona: criterio del equipo (céntrico/turístico = alta actividad comercial y turística).
# AJUSTAR la lista y justificar el criterio en el README.
DISTRITOS = {
    "Miraflores":        {"osm_names": ("Miraflores",), "tipo_zona": "turístico/céntrico"},
    "San Isidro":        {"osm_names": ("San Isidro",), "tipo_zona": "turístico/céntrico"},
    "Barranco":          {"osm_names": ("Barranco",), "tipo_zona": "turístico/céntrico"},
    "San Borja":         {"osm_names": ("San Borja",), "tipo_zona": "turístico/céntrico"},
    "Santiago de Surco": {"osm_names": ("Santiago de Surco", "Surco"), "tipo_zona": "turístico/céntrico"},
    "Cercado de Lima":   {"osm_names": ("Lima", "Cercado de Lima"), "tipo_zona": "turístico/céntrico"},
    "La Molina":         {"osm_names": ("La Molina",), "tipo_zona": "no céntrico"},
    "Ate":               {"osm_names": ("Ate", "Ate Vitarte"), "tipo_zona": "no céntrico"},
    "Santa Anita":       {"osm_names": ("Santa Anita",), "tipo_zona": "no céntrico"},
    "San Juan de Lurigancho": {"osm_names": ("San Juan de Lurigancho",), "tipo_zona": "no céntrico"},
    "Los Olivos":        {"osm_names": ("Los Olivos",), "tipo_zona": "no céntrico"},
    "Villa El Salvador": {"osm_names": ("Villa El Salvador",), "tipo_zona": "no céntrico"},
}

COLUMNAS_CINES = ["osm_id", "nombre", "operador", "direccion", "distrito", "lat", "lon",
                  "pantallas", "web", "fuente", "fecha_extraccion", "parametros"]

_NOMBRE_OSM_OK = re.compile(r"^[\w .'\-áéíóúüñÁÉÍÓÚÜÑ]+$")   # lista blanca: evita inyectar código


def construir_query(nombres_osm, bbox=LIMA_BBOX, admin_level=ADMIN_LEVEL, timeout_s=60):
    """Consulta Overpass. Devuelve la relación del distrito (para saber que el distrito SÍ existe
    en OSM) y los cines (nodos, vías y relaciones) dentro de él, limitados a Lima."""
    for n in nombres_osm:
        if not _NOMBRE_OSM_OK.match(n):
            raise ErrorAPI("parametros", f"Nombre de distrito no permitido para la consulta: {n!r}")
    alt = "|".join(nombres_osm)
    s, w, n_, e = bbox
    return (
        f"[out:json][timeout:{timeout_s}];\n"
        f'area["boundary"="administrative"]["admin_level"="{admin_level}"]["name"~"^({alt})$"]->.d;\n'
        f'(rel(pivot.d)({s},{w},{n_},{e});\n'
        f' nwr["amenity"="cinema"](area.d)({s},{w},{n_},{e}););\n'
        "out center tags;"
    )


def seleccionar_distritos(zona=ZONA_ESTUDIO):
    """Traduce la zona pedida a {distrito: info}.
    'Lima Metropolitana' -> todos los distritos de DISTRITOS; 'Ate' -> solo Ate;
    lista de nombres -> esos distritos; dict -> se usa tal cual."""
    if isinstance(zona, dict):
        return zona
    if isinstance(zona, str):
        if zona.strip().lower() == ZONA_ESTUDIO.lower():
            return dict(DISTRITOS)
        zona = [zona]
    desconocidos = [z for z in zona if z not in DISTRITOS]
    if desconocidos:
        raise ErrorAPI("parametros", f"Zona/distrito no reconocido: {desconocidos}. "
                                     f"Use '{ZONA_ESTUDIO}' o alguno de {list(DISTRITOS)}")
    return {z: DISTRITOS[z] for z in zona}


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _entero(valor):
    m = re.search(r"\d+", str(valor or ""))
    return int(m.group()) if m else None


class ClienteCines(ClienteAPI):
    def __init__(self, endpoints=ENDPOINTS, **kwargs):
        kwargs.setdefault("guardar_en", RUTA_DATOS)
        kwargs.setdefault("timeout", 90)     # Overpass puede tardar
        kwargs.setdefault("espera", 2)
        super().__init__(endpoints[0],
                         headers={"User-Agent": "cines-cartelera-lima/1.0 (proyecto academico UNALM)"},
                         **kwargs)
        self.endpoints = tuple(endpoints)
        self.condiciones = ("Datos © OpenStreetMap contributors, licencia ODbL "
                            "(https://www.openstreetmap.org/copyright). Pocas consultas, con pausa.")

    def validar(self, datos):
        """Overpass debe devolver {'elements': [...]}. Lista vacía = el distrito no se encontró en OSM."""
        if not isinstance(datos, dict) or not isinstance(datos.get("elements"), list):
            raise ErrorAPI("estructura", "Overpass no devolvió la lista 'elements'.")
        if not datos["elements"]:
            raise ErrorAPI("vacia", "Overpass no encontró el distrito (revisa osm_names / admin_level).")

    def _consultar(self, query, nombre_archivo):
        """Prueba cada servidor Overpass; si uno falla por red o saturación, pasa al siguiente."""
        ultimo = None
        for url in self.endpoints:
            self.url_base = url.rstrip("/")
            try:
                return self.get_json("/interpreter", {"data": query}, nombre_archivo), url
            except ErrorAPI as exc:
                if exc.tipo not in ("conexion", "http"):
                    raise
                ultimo = exc
        raise ultimo

    def cines_de_distrito(self, distrito, nombres_osm, zona=ZONA_ESTUDIO):
        """DataFrame (formato cines_df) con los cines de UN distrito. Puede estar vacío (0 cines reales)."""
        slug = re.sub(r"\W+", "_", distrito.lower())
        datos, endpoint = self._consultar(construir_query(nombres_osm), f"overpass_cines_{slug}")
        parametros = json.dumps({"zona": zona, "distrito": distrito, "osm_names": list(nombres_osm),
                                 "bbox": list(LIMA_BBOX), "admin_level": ADMIN_LEVEL,
                                 "amenity": "cinema", "endpoint": endpoint}, ensure_ascii=False)
        ts, filas = _ahora(), []
        for el in datos["elements"]:
            if not isinstance(el, dict) or "id" not in el or "type" not in el:
                continue
            tags = el.get("tags") or {}
            if tags.get("amenity") != "cinema":      # descarta la relación-distrito
                continue
            centro = el.get("center") or {}
            lat, lon = el.get("lat", centro.get("lat")), el.get("lon", centro.get("lon"))
            if lat is None or lon is None:
                continue
            calle = " ".join(x for x in (tags.get("addr:street"), tags.get("addr:housenumber")) if x)
            direccion = (tags.get("addr:full")
                         or ", ".join(x for x in (calle, tags.get("addr:suburb"), tags.get("addr:city")) if x)
                         or None)
            filas.append({
                "osm_id": f"{el['type']}/{el['id']}",
                "nombre": tags.get("name") or tags.get("brand") or tags.get("operator"),
                "operador": tags.get("operator") or tags.get("brand"),
                "direccion": direccion, "distrito": distrito,
                "lat": float(lat), "lon": float(lon),
                "pantallas": _entero(tags.get("screen")),
                "web": tags.get("website") or tags.get("contact:website"),
                "fuente": FUENTE, "fecha_extraccion": ts, "parametros": parametros,
            })
        return pd.DataFrame(filas, columns=COLUMNAS_CINES)

    def obtener_cines_df(self, zona=ZONA_ESTUDIO, pausa=1.5):
        """Devuelve cines_df de la zona pedida (osm_id único). Por defecto: Lima Metropolitana.
        `zona` puede ser 'Lima Metropolitana', un distrito ('Ate'), una lista de distritos o un dict.

        >>> PUNTO DE INTEGRACIÓN: lo recibe Persona 3 (procesamiento).
        cines_df.attrs["errores"]       -> {distrito: mensaje} de los que fallaron
        cines_df.attrs["sin_cines"]     -> distritos encontrados en OSM pero con 0 cines
        """
        distritos = seleccionar_distritos(zona)
        nombre_zona = zona if isinstance(zona, str) else ZONA_ESTUDIO
        partes, errores, sin_cines = [], {}, []
        for i, (nombre, info) in enumerate(distritos.items()):
            try:
                df = self.cines_de_distrito(nombre, info["osm_names"], nombre_zona)
                if df.empty:
                    sin_cines.append(nombre)
                partes.append(df)
            except ErrorAPI as exc:
                errores[nombre] = f"{exc.tipo}: {exc}"
            if pausa and i < len(distritos) - 1:
                time.sleep(pausa)
        if len(errores) == len(distritos):
            raise ErrorAPI("conexion", f"Fallaron todos los distritos: {errores}")
        partes = [p for p in partes if not p.empty]
        cines = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=COLUMNAS_CINES)
        cines = cines.drop_duplicates("osm_id").reset_index(drop=True)
        cines.attrs["errores"], cines.attrs["sin_cines"] = errores, sin_cines
        return cines