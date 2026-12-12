"""Pruebas unitarias para el borrador de src/processing.py."""
import pandas as pd
import pytest

try:
    from src.processing import (
        calcular_indice_oportunidad,
        ejecutar_pipeline_procesamiento,
        integrar_distritos_cines,
        limpiar_peliculas,
        preparar_cines,
        resumen_cadenas,
        resumen_generos,
        resumen_por_zona,
        top_peliculas,
    )
except ImportError:
    from processing import (
        calcular_indice_oportunidad,
        ejecutar_pipeline_procesamiento,
        integrar_distritos_cines,
        limpiar_peliculas,
        preparar_cines,
        resumen_cadenas,
        resumen_generos,
        resumen_por_zona,
        top_peliculas,
    )


def _muestra_distritos():
    return pd.DataFrame([
        {"distrito": "San Juan de Lurigancho", "tipo_zona": "no céntrico", "poblacion": 1038495},
        {"distrito": "Ate", "tipo_zona": "no céntrico", "poblacion": 599196},
        {"distrito": "San Isidro", "tipo_zona": "turístico/céntrico", "poblacion": 54206},
        {"distrito": "Barranco", "tipo_zona": "turístico/céntrico", "poblacion": 29984},
    ])


def _muestra_cines():
    return pd.DataFrame([
        {
            "osm_id": "node/1", "nombre": "Cineplanet SJL", "distrito": "San Juan de Lurigancho",
            "lat": -11.99, "lon": -77.00, "es_cine_comercial": True, "cadena": "cineplanet",
            "en_centro_comercial": True, "mall": "mall aventura", "formato": None,
        },
        {
            "osm_id": "node/1", "nombre": "Cineplanet SJL (duplicado)", "distrito": "San Juan de Lurigancho",
            "lat": -11.99, "lon": -77.00, "es_cine_comercial": True, "cadena": "cineplanet",
            "en_centro_comercial": True, "mall": "mall aventura", "formato": None,
        },
        {
            "osm_id": "node/2", "nombre": "Cineplanet San Isidro", "distrito": "San Isidro",
            "lat": -12.09, "lon": -77.03, "es_cine_comercial": True, "cadena": "cineplanet",
            "en_centro_comercial": False, "mall": None, "formato": "prime",
        },
        {
            "osm_id": "node/3", "nombre": "Cineclub Museo Barranco", "distrito": "Barranco",
            "lat": -12.14, "lon": -77.02, "es_cine_comercial": False, "cadena": None,
            "en_centro_comercial": False, "mall": None, "formato": None,
        },
        {
            "osm_id": "node/4", "nombre": "Cine sin coordenadas", "distrito": "Ate",
            "lat": None, "lon": None, "es_cine_comercial": True, "cadena": "cinestar",
            "en_centro_comercial": False, "mall": None, "formato": None,
        },
    ])


def _muestra_peliculas():
    return pd.DataFrame([
        {
            "movie_id": 10, "titulo": " Película A ", "fecha_estreno": "2026-11-20",
            "generos": ["Acción", "Drama"], "popularity": 95.5, "vote_average": 8.4,
            "vote_count": 120, "idioma_original": "EN",
        },
        {
            "movie_id": 10, "titulo": "Película A duplicada", "fecha_estreno": "2026-11-20",
            "generos": ["Acción"], "popularity": 95.5, "vote_average": 8.4,
            "vote_count": 120, "idioma_original": "en",
        },
        {
            "movie_id": 20, "titulo": "Película B", "fecha_estreno": "",
            "generos": "Comedia, Drama", "popularity": 40.0, "vote_average": 9.1,
            "vote_count": 2, "idioma_original": "es",
        },
        {
            "movie_id": 30, "titulo": "Película C", "fecha_estreno": "fecha-invalida",
            "generos": ["Drama"], "popularity": 60.0, "vote_average": 7.5,
            "vote_count": 50, "idioma_original": "en",
        },
    ])


def test_limpiar_peliculas_deduplica_y_convierte_tipos():
    limpias = limpiar_peliculas(_muestra_peliculas())
    assert len(limpias) == 3
    assert pd.api.types.is_datetime64_any_dtype(limpias["fecha_estreno"])
    assert pd.isna(limpias.loc[limpias["movie_id"] == 20, "fecha_estreno"].iloc[0])
    assert pd.isna(limpias.loc[limpias["movie_id"] == 30, "fecha_estreno"].iloc[0])
    assert limpias.loc[limpias["movie_id"] == 20, "generos"].iloc[0] == ["Comedia", "Drama"]
    assert limpias.loc[limpias["movie_id"] == 10, "titulo"].iloc[0] == "Película A"


def test_preparar_cines_filtra_duplicados_coordenadas_y_no_comerciales():
    todos = preparar_cines(_muestra_cines(), aplicar_regex=False, solo_comerciales=False)
    assert len(todos) == 3  # elimina duplicado node/1 y node/4 sin coordenadas

    comerciales = preparar_cines(_muestra_cines(), aplicar_regex=False, solo_comerciales=True)
    assert len(comerciales) == 2
    assert "Barranco" not in set(comerciales["distrito"])


def test_integrar_y_calcular_indice_maneja_distritos_con_cero_cines():
    integrado = integrar_distritos_cines(_muestra_distritos(), _muestra_cines(), solo_comerciales=True)
    ranking = calcular_indice_oportunidad(integrado)

    assert len(ranking) == 4
    # Ate tiene 0 cines válidos, no debe generar división por cero ni NaN
    fila_ate = ranking[ranking["distrito"] == "Ate"].iloc[0]
    assert fila_ate["num_cines"] == 0
    assert fila_ate["cines_por_100k"] == 0.0
    assert 0 <= fila_ate["indice_oportunidad"] <= 100

    # El primero del ranking siempre tiene índice 100.0
    assert ranking.iloc[0]["indice_oportunidad"] == pytest.approx(100.0)
    assert ranking["indice_oportunidad"].is_monotonic_decreasing


def test_resumenes_y_pipeline_completo():
    resultados = ejecutar_pipeline_procesamiento(
        _muestra_distritos(),
        _muestra_cines(),
        _muestra_peliculas(),
        min_votos_peliculas=5,
    )
    assert set(resultados.keys()) == {
        "peliculas_limpias",
        "cines_preparados",
        "cines_comerciales",
        "distritos_oportunidad",
        "resumen_zona",
        "resumen_cadenas",
        "resumen_generos",
        "top_peliculas",
    }

    # Película B tiene solo 2 votos -> queda fuera del top con min_votos=5
    assert list(resultados["top_peliculas"]["movie_id"]) == [10, 30]
    assert resultados["resumen_cadenas"].iloc[0]["cadena"] == "cineplanet"
    assert resultados["resumen_cadenas"].iloc[0]["participacion_pct"] == pytest.approx(100.0)
    assert resultados["resumen_generos"].iloc[0]["genero"] == "Drama"
    assert len(resultados["resumen_zona"]) == 2