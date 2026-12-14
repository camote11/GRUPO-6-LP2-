"""Pruebas de src/processing.py (Integrante 3).

Cada prueba arma una tabla pequeña a mano con el caso que se quiere comprobar.
Ejecutar desde la raíz del proyecto:  python -m pytest -q tests/test_processing.py
"""
import pandas as pd
import pytest

from src.processing import (
    a_booleano,
    calcular_indice_oportunidad,
    cines_sin_cruce,
    ejecutar_pipeline_procesamiento,
    integrar_distritos_cines,
    limpiar_cines,
    limpiar_peliculas,
    normalizar_clave,
    resumen_generos,
    top_peliculas,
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


# ---------------------------------------------------------------------------
# 2. Integración por distrito
# ---------------------------------------------------------------------------
def distritos_ejemplo():
    return pd.DataFrame([
        {"distrito": "San Juan de Lurigancho", "tipo_zona": "no céntrico", "poblacion": 1038495},
        {"distrito": "Ate", "tipo_zona": "no céntrico", "poblacion": 599196},
        {"distrito": "San Isidro", "tipo_zona": "turístico/céntrico", "poblacion": 54206},
        {"distrito": "Barranco", "tipo_zona": "turístico/céntrico", "poblacion": 29984},
    ])


def comerciales_ejemplo():
    # Cines limpios y solo comerciales, como llegan a la integración
    cines = limpiar_cines(cines_ejemplo())
    return cines[cines["es_cine_comercial"]]


def test_integrar_conserva_todos_los_distritos_y_cuenta_cines():
    tabla = integrar_distritos_cines(distritos_ejemplo(), comerciales_ejemplo()).set_index("distrito")
    assert len(tabla) == 4
    assert tabla.at["San Juan de Lurigancho", "num_cines"] == 1
    assert tabla.at["San Juan de Lurigancho", "cines_en_mall"] == 1
    assert tabla.at["San Isidro", "cadena_principal"] == "cineplanet"
    # Ate (su cine no tenía coordenadas) y Barranco (solo un cineclub) quedan con 0, no NaN
    assert tabla.at["Ate", "num_cines"] == 0
    assert tabla.at["Barranco", "num_cines"] == 0
    assert tabla.at["Barranco", "cadena_principal"] == "Sin oferta"


def test_integrar_tolera_diferencias_de_escritura_en_el_distrito():
    cines = comerciales_ejemplo().copy()
    cines.loc[cines["osm_id"] == "node/2", "distrito"] = "SAN ISIDRO "
    tabla = integrar_distritos_cines(distritos_ejemplo(), cines).set_index("distrito")
    assert tabla.at["San Isidro", "num_cines"] == 1


def test_distrito_repetido_en_poblacion_lanza_error():
    distritos = pd.concat([distritos_ejemplo(), distritos_ejemplo().iloc[[1]]], ignore_index=True)
    with pytest.raises(ValueError, match="repetidos"):
        integrar_distritos_cines(distritos, comerciales_ejemplo())


def test_poblacion_invalida_lanza_error():
    distritos = distritos_ejemplo()
    distritos["poblacion"] = distritos["poblacion"].astype(object)  # permite mezclar texto, como en un CSV
    distritos.loc[0, "poblacion"] = "sin dato"
    with pytest.raises(ValueError, match="positivo"):
        integrar_distritos_cines(distritos, comerciales_ejemplo())


def test_cines_sin_cruce_reporta_distritos_fuera_de_la_tabla():
    cines = comerciales_ejemplo().copy()
    cines.loc[cines["osm_id"] == "node/2", "distrito"] = "Magdalena del Mar"
    fuera = cines_sin_cruce(distritos_ejemplo(), cines)
    assert list(fuera["osm_id"]) == ["node/2"]


# ---------------------------------------------------------------------------
# 3. Índice de oportunidad
# ---------------------------------------------------------------------------
def test_indice_con_los_datos_del_notebook():
    # SJL y Ate con 2 cines cada uno: Ate debe dar 57.70, como en la interpretación del notebook
    tabla = pd.DataFrame([
        {"distrito": "San Juan de Lurigancho", "poblacion": 1038495, "num_cines": 2},
        {"distrito": "Ate", "poblacion": 599196, "num_cines": 2},
        {"distrito": "Villa El Salvador", "poblacion": 393254, "num_cines": 2},
        {"distrito": "San Isidro", "poblacion": 54206, "num_cines": 5},
    ])
    ranking = calcular_indice_oportunidad(tabla).set_index("distrito")
    assert ranking.at["San Juan de Lurigancho", "indice_oportunidad"] == pytest.approx(100.0)
    assert ranking.at["Ate", "indice_oportunidad"] == pytest.approx(57.70, abs=0.01)
    assert ranking.at["San Juan de Lurigancho", "ranking"] == 1


def test_prioridad_respeta_los_umbrales():
    # Índices resultantes: 100, 50, 15 y 14 -> los límites 50 y 15 entran en el tramo superior
    tabla = pd.DataFrame({
        "distrito": ["A", "B", "C", "D"],
        "poblacion": [1000, 500, 150, 140],
        "num_cines": [0, 0, 0, 0],
    })
    prioridad = calcular_indice_oportunidad(tabla).set_index("distrito")["prioridad"]
    assert prioridad.to_dict() == {"A": "Alta", "B": "Alta", "C": "Media", "D": "Baja"}


def test_distrito_sin_cines_no_divide_entre_cero():
    tabla = pd.DataFrame([{"distrito": "Ate", "poblacion": 599196, "num_cines": 0}])
    fila = calcular_indice_oportunidad(tabla).iloc[0]
    assert fila["cines_por_100k"] == 0
    assert fila["hab_por_cine"] == 599196
    assert fila["indice_oportunidad"] == pytest.approx(100.0)


# ---------------------------------------------------------------------------
# 4. Resúmenes y flujo completo
# ---------------------------------------------------------------------------
def test_resumen_generos_no_cuenta_estrenos_sin_votos_en_la_calificacion():
    tabla = resumen_generos(limpiar_peliculas(peliculas_ejemplo())).set_index("genero")
    # Drama: 3 películas (A, estreno y C), pero solo 2 con votos suficientes
    assert tabla.at["Drama", "peliculas"] == 3
    assert tabla.at["Drama", "con_votos"] == 2
    assert tabla.at["Drama", "calificacion_promedio"] == pytest.approx((8.4 + 7.0) / 2)
    # Comedia solo tiene el estreno sin votos: se cuenta, pero sin calificación
    assert tabla.at["Comedia", "peliculas"] == 1
    assert pd.isna(tabla.at["Comedia", "calificacion_promedio"])


def test_top_peliculas_excluye_las_que_no_llegan_al_minimo():
    top = top_peliculas(limpiar_peliculas(peliculas_ejemplo()), min_votos=5)
    assert list(top["movie_id"]) == [1, 3]


def test_pipeline_devuelve_las_tablas_que_usa_el_notebook():
    resultados = ejecutar_pipeline_procesamiento(distritos_ejemplo(), cines_ejemplo(), peliculas_ejemplo())
    assert set(resultados) == {
        "peliculas_limpias", "cines_preparados", "cines_comerciales", "cines_sin_cruce",
        "distritos_oportunidad", "resumen_zona", "resumen_cadenas", "resumen_generos", "top_peliculas",
    }
    # El cineclub queda en cines_preparados, pero no en cines_comerciales
    assert "node/3" in set(resultados["cines_preparados"]["osm_id"])
    assert "node/3" not in set(resultados["cines_comerciales"]["osm_id"])
    # Columnas que lee el notebook
    columnas = {"ranking", "distrito", "tipo_zona", "poblacion", "num_cines",
                "cines_por_100k", "indice_oportunidad", "prioridad"}
    assert columnas <= set(resultados["distritos_oportunidad"].columns)
    assert resultados["resumen_cadenas"].iloc[0]["participacion_pct"] == pytest.approx(100.0)
