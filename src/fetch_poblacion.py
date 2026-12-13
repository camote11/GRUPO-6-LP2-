"""Población por distrito de Lima Metropolitana. Módulo del Integrante 2.

Entrega `distritos_df` con cargar_poblacion():
    distrito, tipo_zona, poblacion, superficie_km2, anio, fuente_dato,
    fuente, fecha_extraccion, parametros

SUPUESTO: INEI no ofrece una API estable por distrito. Se usa un CSV versionado:
    referencia/poblacion_distritos.csv   (columnas: distrito, poblacion, anio, fuente_dato[, superficie_km2])
Si no existe, se usan los valores de respaldo del Censo 2017 que están abajo.
>>> VERIFICAR las cifras contra INEI (Censos Nacionales 2017 o proyección vigente) antes de entregar.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from src.config import RAIZ
from src.fetch_cines import DISTRITOS
from src.http_client import ErrorAPI

RUTA_CSV = RAIZ / "referencia" / "poblacion_distritos.csv"
ANIO_RESPALDO = 2017
FUENTE_RESPALDO = "INEI - Censos Nacionales 2017 (valores de respaldo; VERIFICAR)"
POBLACION_RESPALDO = {
    "Miraflores": 99337, "San Isidro": 54206, "Barranco": 29984, "San Borja": 111928,
    "Santiago de Surco": 329152, "Cercado de Lima": 268352, "La Molina": 132498, "Ate": 599196,
    "Santa Anita": 184614, "San Juan de Lurigancho": 1038495, "Los Olivos": 325884,
    "Villa El Salvador": 393254,
}
COLUMNAS_DISTRITOS = ["distrito", "tipo_zona", "poblacion", "superficie_km2", "anio", "fuente_dato",
                      "fuente", "fecha_extraccion", "parametros"]
REQUERIDAS = ["distrito", "poblacion", "anio", "fuente_dato"]


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _respaldo():
    return pd.DataFrame({"distrito": list(POBLACION_RESPALDO), "poblacion": list(POBLACION_RESPALDO.values()),
                         "anio": ANIO_RESPALDO, "fuente_dato": FUENTE_RESPALDO})


def cargar_poblacion(ruta=None, distritos=None):
    """Devuelve distritos_df validado: todos los distritos pedidos, población entera > 0.

    >>> PUNTO DE INTEGRACIÓN: lo recibe Persona 3. Une con cines_df por la columna 'distrito'.
    """
    distritos = distritos or DISTRITOS
    ruta = Path(ruta) if ruta else RUTA_CSV
    if ruta.exists():
        base = pd.read_csv(ruta, encoding="utf-8")
        faltan = [c for c in REQUERIDAS if c not in base.columns]
        if faltan:
            raise ErrorAPI("estructura", f"{ruta.name}: faltan las columnas {faltan}")
        origen, fuente = "csv", f"CSV local ({ruta.name})"
    else:
        base, origen, fuente = _respaldo(), "respaldo_en_codigo", "Valores de respaldo en fetch_poblacion.py"

    base["distrito"] = base["distrito"].astype(str).str.strip()
    base["poblacion"] = pd.to_numeric(base["poblacion"], errors="coerce")
    if base["poblacion"].isna().any() or (base["poblacion"] <= 0).any():
        raise ErrorAPI("estructura", "La columna 'poblacion' debe ser numérica y mayor que 0.")
    if "superficie_km2" not in base.columns:
        base["superficie_km2"] = float("nan")
    base["superficie_km2"] = pd.to_numeric(base["superficie_km2"], errors="coerce")
    base = base.drop_duplicates("distrito")

    ausentes = sorted(set(distritos) - set(base["distrito"]))
    if ausentes:
        raise ErrorAPI("vacia", f"Faltan distritos en la fuente de población: {ausentes}")

    df = base[base["distrito"].isin(distritos)].copy()
    df["poblacion"] = df["poblacion"].astype(int)
    df["tipo_zona"] = df["distrito"].map(lambda d: distritos[d]["tipo_zona"])
    df["fuente"] = fuente
    df["fecha_extraccion"] = _ahora()
    df["parametros"] = json.dumps({"origen": origen, "archivo": ruta.name, "distritos": list(distritos)},
                                  ensure_ascii=False)
    df = df[COLUMNAS_DISTRITOS].reset_index(drop=True)
    df.attrs["origen"] = origen
    return df


def guardar_csv_respaldo(ruta=None):
    """Crea referencia/poblacion_distritos.csv con los valores de respaldo para que el equipo
    los verifique contra INEI y los corrija a mano."""
    ruta = Path(ruta) if ruta else RUTA_CSV
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _respaldo().assign(superficie_km2="").to_csv(ruta, index=False, encoding="utf-8")
    return ruta


def descargar_csv(url, destino=None, timeout=15, sesion=None):
    """Alternativa: baja un CSV ya preparado (mismas columnas) y lo guarda en referencia/."""
    destino = Path(destino) if destino else RUTA_CSV
    sesion = sesion or requests.Session()
    try:
        r = sesion.get(url, timeout=timeout)
    except requests.exceptions.RequestException as exc:
        raise ErrorAPI("conexion", f"No se pudo descargar {url}: {exc}") from exc
    if r.status_code != 200:
        raise ErrorAPI("http", f"HTTP {r.status_code} al descargar la población")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(r.content)
    return destino