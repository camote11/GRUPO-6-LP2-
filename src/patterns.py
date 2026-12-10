"""Expresiones regulares del proyecto (Integrante 2).

Dos expresiones regulares, ambas con límites de palabra (\\b) y aplicadas sobre texto SIN tildes
(el texto siempre pasa antes por `normalizar`):

REGEX_CADENA    -> ¿es un cine comercial? Descarta cine clubs, escuelas, museos... y captura la
                   cadena (grupo `cadena`): Cineplanet, Cinemark, Cinépolis, Cinestar, UVK...
REGEX_UBICACION -> ¿en qué tipo de local está? Captura el centro comercial (grupo `mall`) y el
                   formato de sala (grupo `formato`: IMAX, 4DX, XD, Prime, VIP...).

Uso analítico (ver aplicar_patrones): concentración de mercado por cadena y por distrito, y
porcentaje de cines dentro de malls o con formatos premium según el tipo de zona.
Son heurísticas: documentar falsos negativos (p. ej. "Cineplanet Alcázar" no dice "mall").

Auto-prueba rápida:  python -m src.patterns
"""
import re
import unicodedata

import pandas as pd


def normalizar(texto):
    """Minúsculas, sin tildes, sin signos raros y con espacios colapsados. None/NaN -> ''."""
    if texto is None or (isinstance(texto, float) and texto != texto):
        return ""
    t = unicodedata.normalize("NFKD", str(texto))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^\w\s\.]", " ", t)          # quita guiones, comas, comillas
    return re.sub(r"\s+", " ", t).strip()


_EXCLUIR = r"club|escuela|museo|academia|festival|cineteca|instituto|taller|autocine"
_CADENAS = (r"cine\s?planet|cine\s?mark|cinepolis|cine\s?star|cine\s?plus|cine\s?max|uvk|"
            r"movie\s?time|cinerama")
_GENERICO = r"cines?|cinemas?|multicines?"

# Regex 1: cine comercial + cadena
REGEX_CADENA = re.compile(
    rf"^(?!.*\b(?:{_EXCLUIR})\b)"                 # descarta lo que no es cine comercial
    rf"(?:(?=.*\b(?P<cadena>{_CADENAS})\b)"       # cadena conocida (se captura el nombre)
    rf"|(?=.*\b(?:{_GENERICO})\b))"               # o la palabra genérica "cine"
)

_MALLS = (r"real\s+plaza|jockey\s+plaza|jockey|larcomar|mega\s?plaza|plaza\s+norte|open\s+plaza|"
          r"mall\s+del\s+sur|mall\s+aventura|mall|centro\s+comercial|c\.\s?c\.")
_FORMATOS = r"imax|4dx|xd|prime|vip|premium|3d|macro\s?xe|dolby"

# Regex 2: centro comercial y formato de sala (los dos son opcionales e independientes)
REGEX_UBICACION = re.compile(
    rf"^(?:(?=.*\b(?P<mall>{_MALLS})(?:\b|(?<=\.)))|)"
    rf"(?:(?=.*\b(?P<formato>{_FORMATOS})\b)|)"
)


def detectar_cadena(nombre=None, operador=None):
    """-> {'es_cine_comercial': bool, 'cadena': str | None}"""
    texto = normalizar(" ".join(str(x) for x in (nombre, operador) if x))
    m = REGEX_CADENA.match(texto)
    cadena = m.group("cadena") if m else None
    return {"es_cine_comercial": bool(m), "cadena": re.sub(r"\s", "", cadena) if cadena else None}


def detectar_ubicacion(nombre=None, direccion=None):
    """-> {'en_centro_comercial': bool, 'mall': str | None, 'formato': str | None}"""
    texto = normalizar(" ".join(str(x) for x in (nombre, direccion) if x))
    m = REGEX_UBICACION.match(texto)
    mall = m.group("mall") if m else None
    formato = m.group("formato") if m else None
    return {"en_centro_comercial": mall is not None,
            "mall": re.sub(r"\s+", " ", mall) if mall else None,
            "formato": re.sub(r"\s", "", formato) if formato else None}


def clasificar_cine(nombre=None, direccion=None, operador=None):
    """Aplica las dos regex a un cine."""
    return {**detectar_cadena(nombre, operador), **detectar_ubicacion(nombre, direccion)}


def aplicar_patrones(df, col_nombre="nombre", col_direccion="direccion", col_operador="operador"):
    """Agrega es_cine_comercial, cadena, en_centro_comercial, mall y formato a un cines_df."""
    d = df.copy()
    info = pd.DataFrame(
        [clasificar_cine(r.get(col_nombre), r.get(col_direccion), r.get(col_operador))
         for r in d.to_dict("records")],
        index=d.index,
    )
    return pd.concat([d, info], axis=1)


def _autoprueba():
    for nombre, esperado, cadena in [
        ("Cinemark Jockey Plaza", True, "cinemark"), ("CINÉPOLIS Atocongo", True, "cinepolis"),
        ("Cine Planet San Miguel", True, "cineplanet"), ("Gran Cine Cinemark", True, "cinemark"),
        ("UVK Multicines", True, "uvk"), ("Cine Perú", True, None),
        ("Cine Club Miraflores", False, None), ("Escuela de Cine", False, None),
        ("Cinemática Academia", False, None), ("Discinesia SAC", False, None),
    ]:
        r = detectar_cadena(nombre)
        assert r["es_cine_comercial"] is esperado and r["cadena"] == cadena, (nombre, r)
    for nombre, direccion, mall, formato in [
        ("Cineplanet Real Plaza Salaverry", None, "real plaza", None),
        ("Cine en el Jockey Plaza", None, "jockey plaza", None),
        ("Cine Mall del Sur", "Atocongo", "mall del sur", None),
        ("Cinemark", "C.C. Plaza Norte, Independencia", "plaza norte", None),
        ("Cinépolis IMAX", "Av. Javier Prado 100", None, "imax"),
        ("Cinemark Jockey Plaza XD", None, "jockey plaza", "xd"),
        ("Cine Perú", "Av. Larco 123", None, None),
        ("Cine Premiumcorp", None, None, None),     # \b evita 'premium' dentro de otra palabra
    ]:
        r = detectar_ubicacion(nombre, direccion)
        assert r["mall"] == mall and r["formato"] == formato, (nombre, r)
    assert normalizar("  CINÉPOLIS  Ñandú ") == "cinepolis nandu" and normalizar(None) == ""
    print("patterns: todas las pruebas OK")


if __name__ == "__main__":
    _autoprueba()