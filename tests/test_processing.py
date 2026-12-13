"""Pruebas de src/processing.py (Integrante 3).

Cada prueba arma una tabla pequeña a mano con el caso que se quiere comprobar.
Ejecutar desde la raíz del proyecto:  python -m pytest -q tests/test_processing.py
"""
import pandas as pd
import pytest

from src.processing import (
    a_booleano,
    limpiar_cines,
    limpiar_peliculas,
    normalizar_clave,
)


# ---------------------------------------------------------------------------
# Datos de prueba
# ---------------------------------------------------------------------------
def cine(osm_id, nombre, distrito, lat=-12.09, lon=-77.03, comercial=True, cadena="cineplanet", mall=False):
    return {"osm_id": osm_id, "nombre": nombre, "distrito": distrito, "lat": lat, "lon": lon,
            "es_cine_comercial": comercial, "cadena": cadena, "en_centro_comercial": mall,
            "mall": None, "formato": None}


def cines_ejemplo():
    return pd.DataFrame([
        cine("node/1", "Cineplanet SJL", "San Juan de Lurigancho", -11.99, -77.00, mall=True),
        cine("node/1", "Cineplanet SJL (repetido)", "San Juan de Lurigancho", -11.99, -77.00, mall=True),
        cine("node/2", "Cineplanet San Isidro", "San Isidro", -12.0900, -77.0300),
        cine("node/3", "Cine Club Barranco", "Barranco", -12.14, -77.02, comercial=False, cadena=None),
        cine("node/4", "Cinestar Ate", "Ate", None, None, cadena="cinestar"),
    ])


def peliculas_ejemplo():
    return pd.DataFrame([
        {"movie_id": 1, "titulo": " Película A ", "fecha_estreno": "2026-11-20", "generos": ["Acción", "Drama"],
         "popularity": 95.5, "vote_average": 8.4, "vote_count": 120, "idioma_original": "EN"},
        {"movie_id": 1, "titulo": "Película A (repetida)", "fecha_estreno": "2026-11-20", "generos": ["Acción"],
         "popularity": 95.5, "vote_average": 8.4, "vote_count": 120, "idioma_original": "en"},
        {"movie_id": 2, "titulo": "Estreno sin votos", "fecha_estreno": "", "generos": "Comedia, Drama",
         "popularity": 40.0, "vote_average": 0.0, "vote_count": 0, "idioma_original": "es"},
        {"movie_id": 3, "titulo": "Película C", "fecha_estreno": "no-es-fecha", "generos": ["Drama"],
         "popularity": 60.0, "vote_average": 7.0, "vote_count": 50, "idioma_original": "en"},
    ])


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def test_normalizar_clave_ignora_tildes_mayusculas_y_espacios():
    assert normalizar_clave("  San Juan  de Lurigancho ") == "SAN JUAN DE LURIGANCHO"
    assert normalizar_clave("Breña") == normalizar_clave("BRENA")
    assert normalizar_clave(None) == ""


def test_a_booleano_lee_el_texto_de_un_csv():
    serie = pd.Series([True, "False", "True", "0", None, "sí"])
    assert a_booleano(serie).tolist() == [True, False, True, False, False, True]


# ---------------------------------------------------------------------------
# 1. Limpieza
# ---------------------------------------------------------------------------
def test_limpiar_peliculas_quita_duplicados_y_corrige_tipos():
    df = limpiar_peliculas(peliculas_ejemplo())
    assert len(df) == 3
    assert df.loc[0, "titulo"] == "Película A"
    assert pd.api.types.is_datetime64_any_dtype(df["fecha_estreno"])
    assert df["fecha_estreno"].isna().sum() == 2       # vacía y mal escrita -> NaT
    assert df.loc[1, "generos"] == ["Comedia", "Drama"]  # texto del CSV -> lista


def test_estreno_sin_votos_no_tiene_calificacion_valida():
    df = limpiar_peliculas(peliculas_ejemplo(), min_votos=5).set_index("movie_id")
    assert pd.isna(df.at[2, "calificacion_valida"])
    assert df.at[3, "calificacion_valida"] == 7.0


def test_limpiar_cines_quita_repetidos_y_sin_coordenadas():
    df = limpiar_cines(cines_ejemplo())
    assert sorted(df["osm_id"]) == ["node/1", "node/2", "node/3"]


def test_cineclub_en_texto_false_no_cuenta_como_comercial():
    cines = cines_ejemplo()
    cines["es_cine_comercial"] = cines["es_cine_comercial"].astype(str)  # como llega desde un CSV
    df = limpiar_cines(cines)
    assert not df.set_index("osm_id").at["node/3", "es_cine_comercial"]


def test_mismo_cine_con_otro_osm_id_se_marca_como_duplicado():
    copia = cine("way/9", "CINEPLANET San Isidro", "San Isidro", -12.0903, -77.0302)  # ~40 m del node/2
    lejos = cine("way/10", "Cineplanet San Isidro", "San Isidro", -12.20, -76.95)     # mismo nombre, lejos
    df = limpiar_cines(pd.concat([cines_ejemplo(), pd.DataFrame([copia, lejos])], ignore_index=True))
    marcados = df.set_index("osm_id")["posible_duplicado"]
    assert marcados["way/9"] and not marcados["node/2"] and not marcados["way/10"]


def test_quitar_duplicados_cercanos_los_descarta():
    copia = cine("way/9", "CINEPLANET San Isidro", "San Isidro", -12.0903, -77.0302)
    cines = pd.concat([cines_ejemplo(), pd.DataFrame([copia])], ignore_index=True)
    assert "way/9" not in set(limpiar_cines(cines, quitar_duplicados_cercanos=True)["osm_id"])
