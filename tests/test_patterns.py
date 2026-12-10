import pandas as pd
import pytest

from src.patterns import (REGEX_CADENA, REGEX_UBICACION, aplicar_patrones, detectar_cadena,
                          detectar_ubicacion, normalizar)


@pytest.mark.parametrize("nombre,esperado,cadena", [
    ("Cinemark Jockey Plaza", True, "cinemark"),
    ("CINÉPOLIS Atocongo", True, "cinepolis"),
    ("Cine Planet San Miguel", True, "cineplanet"),
    ("Gran Cine Cinemark", True, "cinemark"),
    ("UVK Multicines", True, "uvk"),
    ("Cine Perú", True, None),
    ("Cine Club Miraflores", False, None),
    ("Escuela de Cine", False, None),
    ("Cinemática Academia", False, None),    # \b: 'cinematica' no es la palabra 'cine'
    ("Discinesia SAC", False, None),
])
def test_regex_cadena(nombre, esperado, cadena):
    r = detectar_cadena(nombre)
    assert r["es_cine_comercial"] is esperado and r["cadena"] == cadena


@pytest.mark.parametrize("nombre,direccion,mall,formato", [
    ("Cineplanet Real Plaza Salaverry", None, "real plaza", None),
    ("Cine en el Jockey Plaza", None, "jockey plaza", None),
    ("Cine Mall del Sur", "Atocongo", "mall del sur", None),
    ("Cinemark", "C.C. Plaza Norte, Independencia", "plaza norte", None),
    ("Cinépolis IMAX", "Av. Javier Prado 100", None, "imax"),
    ("Cinemark Jockey Plaza XD", None, "jockey plaza", "xd"),
    ("Cine Perú", "Av. Larco 123", None, None),
    ("Cine Premiumcorp", None, None, None),  # \b evita 'premium' dentro de otra palabra
])
def test_regex_ubicacion(nombre, direccion, mall, formato):
    r = detectar_ubicacion(nombre, direccion)
    assert r["mall"] == mall and r["formato"] == formato
    assert r["en_centro_comercial"] is (mall is not None)


def test_normalizar():
    assert normalizar("  CINÉPOLIS  Ñandú ") == "cinepolis nandu"
    assert normalizar(None) == "" and normalizar(float("nan")) == ""


def test_usan_limites_de_palabra():
    assert r"\b" in REGEX_CADENA.pattern and r"\b" in REGEX_UBICACION.pattern


def test_aplicar_patrones_sobre_dataframe():
    df = pd.DataFrame({"nombre": ["Cinemark Jockey Plaza", "Cine Club X", None],
                       "direccion": [None, None, "Av. Brasil"], "operador": [None, None, None]})
    out = aplicar_patrones(df)
    assert list(out["es_cine_comercial"]) == [True, False, False]
    assert out.loc[0, "cadena"] == "cinemark" and out.loc[0, "en_centro_comercial"]
    assert len(out) == 3