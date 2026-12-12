"""Limpieza, integración y cálculo de métricas para cines y cartelera en Lima."""

import pandas as pd

try:
    from src.patterns import aplicar_patrones
except ImportError:
    aplicar_patrones = None

COLUMNAS_PATRONES = (
    "es_cine_comercial",
    "cadena",
    "en_centro_comercial",
    "mall",
    "formato",
)


def _normalizar_generos(valor):
    """Convierte el campo de géneros en una lista de textos limpios."""
    if isinstance(valor, list):
        return [str(g).strip() for g in valor if str(g).strip()]
    if pd.isna(valor):
        return []
    texto = str(valor).strip()
    if not texto:
        return []
    return [g.strip() for g in texto.split(",") if g.strip()]


def limpiar_peliculas(peliculas_df):
    """Limpia duplicados y corrige tipos en la tabla de cartelera de TMDB."""
    df = peliculas_df.copy()
    if df.empty:
        return df.reset_index(drop=True)

    if "movie_id" in df.columns:
        df = df.drop_duplicates(subset=["movie_id"], keep="first")

    if "titulo" in df.columns:
        df["titulo"] = df["titulo"].astype(str).str.strip()

    if "idioma_original" in df.columns:
        df["idioma_original"] = df["idioma_original"].astype(str).str.strip().str.lower()

    if "fecha_estreno" in df.columns:
        df["fecha_estreno"] = pd.to_datetime(df["fecha_estreno"], errors="coerce")

    for col in ("popularity", "vote_average", "vote_count"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "vote_count" in df.columns:
        df["vote_count"] = df["vote_count"].fillna(0).astype(int)

    if "generos" in df.columns:
        df["generos"] = df["generos"].apply(_normalizar_generos)

    return df.reset_index(drop=True)


def preparar_cines(cines_df, aplicar_regex=True, solo_comerciales=False):
    """Depura registros de OpenStreetMap y aplica patrones regex si faltan."""
    df = cines_df.copy()
    if df.empty:
        for col in ("es_cine_comercial", "en_centro_comercial"):
            if col not in df.columns:
                df[col] = pd.Series(dtype=bool)
        for col in ("cadena", "mall", "formato"):
            if col not in df.columns:
                df[col] = pd.Series(dtype="object")
        return df.reset_index(drop=True)

    if "osm_id" in df.columns:
        df = df.drop_duplicates(subset=["osm_id"], keep="first")

    if "distrito" in df.columns:
        df["distrito"] = df["distrito"].astype(str).str.strip()

    if {"lat", "lon"}.issubset(df.columns):
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        df = df.dropna(subset=["lat", "lon"])

    faltan_patrones = any(col not in df.columns for col in COLUMNAS_PATRONES)
    if aplicar_regex and faltan_patrones and aplicar_patrones is not None:
        df = aplicar_patrones(df)

    if "es_cine_comercial" not in df.columns:
        df["es_cine_comercial"] = True
    df["es_cine_comercial"] = df["es_cine_comercial"].fillna(False).astype(bool)

    if "en_centro_comercial" not in df.columns:
        df["en_centro_comercial"] = False
    df["en_centro_comercial"] = df["en_centro_comercial"].fillna(False).astype(bool)

    for col in ("cadena", "mall", "formato"):
        if col not in df.columns:
            df[col] = None

    if solo_comerciales:
        df = df[df["es_cine_comercial"]].copy()

    return df.reset_index(drop=True)


def _cadena_mas_frecuente(serie):
    limpia = serie.dropna().astype(str).str.strip()
    limpia = limpia[limpia != ""]
    if limpia.empty:
        return "Sin cadena"
    return str(limpia.value_counts().index[0])


def integrar_distritos_cines(distritos_df, cines_df, solo_comerciales=True):
    """Cruza la población distrital con el conteo de cines y calcula indicadores base."""
    base = distritos_df.copy()
    base["distrito"] = base["distrito"].astype(str).str.strip()
    base["poblacion"] = pd.to_numeric(base["poblacion"], errors="coerce")
    if base["poblacion"].isna().any() or (base["poblacion"] <= 0).any():
        raise ValueError("La columna 'poblacion' debe tener valores numéricos positivos.")

    cines = preparar_cines(cines_df, solo_comerciales=solo_comerciales)

    if cines.empty:
        agregado = pd.DataFrame(
            columns=["distrito", "num_cines", "cines_en_mall", "cadenas_distintas", "cadena_principal"]
        )
    else:
        agregado = (
            cines.groupby("distrito", as_index=False)
            .agg(
                num_cines=("distrito", "size"),
                cines_en_mall=("en_centro_comercial", lambda s: int(s.sum())),
                cadenas_distintas=("cadena", lambda s: int(s.dropna().nunique())),
                cadena_principal=("cadena", _cadena_mas_frecuente),
            )
        )

    integrado = base.merge(agregado, on="distrito", how="left")
    for col in ("num_cines", "cines_en_mall", "cadenas_distintas"):
        integrado[col] = integrado[col].fillna(0).astype(int)
    integrado["cadena_principal"] = integrado["cadena_principal"].fillna("Sin oferta")

    integrado["cines_por_100k"] = (integrado["num_cines"] / integrado["poblacion"]) * 100_000
    # Se suma 1 al denominador para evitar división por cero en distritos sin cines
    integrado["hab_por_cine"] = integrado["poblacion"] / (integrado["num_cines"] + 1)

    return integrado.reset_index(drop=True)


def _nivel_prioridad(indice):
    if indice >= 50:
        return "Alta"
    if indice >= 15:
        return "Media"
    return "Baja"


def calcular_indice_oportunidad(distritos_integrados_df):
    """Calcula el índice de oportunidad (0 a 100) y ordena el ranking de distritos."""
    df = distritos_integrados_df.copy()
    if df.empty:
        df["indice_oportunidad"] = pd.Series(dtype=float)
        df["prioridad"] = pd.Series(dtype="object")
        return df

    if "hab_por_cine" not in df.columns:
        df["hab_por_cine"] = df["poblacion"] / (df["num_cines"] + 1)

    max_demanda = float(df["hab_por_cine"].max())
    if max_demanda > 0:
        df["indice_oportunidad"] = (df["hab_por_cine"] / max_demanda) * 100.0
    else:
        df["indice_oportunidad"] = 0.0

    df["prioridad"] = df["indice_oportunidad"].apply(_nivel_prioridad)
    df = df.sort_values(
        by=["indice_oportunidad", "poblacion"],
        ascending=[False, False],
    ).reset_index(drop=True)
    df["ranking"] = df.index + 1
    return df


def resumen_por_zona(distritos_oportunidad_df):
    """Agrupa población, cines e índice promedio según el tipo de zona."""
    if distritos_oportunidad_df.empty or "tipo_zona" not in distritos_oportunidad_df.columns:
        return pd.DataFrame(
            columns=["tipo_zona", "num_distritos", "poblacion_total", "total_cines", "cines_por_100k_zona", "indice_promedio"]
        )

    resumen = (
        distritos_oportunidad_df.groupby("tipo_zona", as_index=False)
        .agg(
            num_distritos=("distrito", "count"),
            poblacion_total=("poblacion", "sum"),
            total_cines=("num_cines", "sum"),
            indice_promedio=("indice_oportunidad", "mean"),
        )
    )
    resumen["cines_por_100k_zona"] = (resumen["total_cines"] / resumen["poblacion_total"]) * 100_000
    return resumen.sort_values("indice_promedio", ascending=False).reset_index(drop=True)


def resumen_cadenas(cines_df, solo_comerciales=True):
    """Calcula la cantidad de locales y participación porcentual por cadena."""
    cines = preparar_cines(cines_df, solo_comerciales=solo_comerciales)
    if cines.empty:
        return pd.DataFrame(columns=["cadena", "locales", "participacion_pct"])

    serie = cines["cadena"].fillna("Sin cadena / Independiente").replace("", "Sin cadena / Independiente")
    tabla = serie.value_counts().rename_axis("cadena").reset_index(name="locales")
    total = int(tabla["locales"].sum())
    tabla["participacion_pct"] = (tabla["locales"] / total) * 100.0 if total > 0 else 0.0
    return tabla


def resumen_generos(peliculas_df, min_votos=5):
    """Resume frecuencia total y calificaciones por género sin sesgar con estrenos sin votos."""
    df = limpiar_peliculas(peliculas_df)
    columnas = ["genero", "peliculas", "con_votos", "calificacion_promedio", "calificacion_mediana"]

    if df.empty or "generos" not in df.columns:
        return pd.DataFrame(columns=columnas)

    # En TMDB un estreno sin reseñas trae 0.0; se pasa a NaN para no bajar el promedio ni la mediana
    if "vote_count" in df.columns and min_votos > 0:
        df["calif_valida"] = df["vote_average"].where(df["vote_count"] >= min_votos)
    else:
        df["calif_valida"] = df["vote_average"]

    explotado = df.explode("generos").dropna(subset=["generos"])
    explotado = explotado[explotado["generos"].astype(str).str.strip() != ""]
    if explotado.empty:
        return pd.DataFrame(columns=columnas)

    tabla = (
        explotado.groupby("generos", as_index=False)
        .agg(
            peliculas=("generos", "size"),
            con_votos=("calif_valida", lambda s: int(s.notna().sum())),
            calificacion_promedio=("calif_valida", "mean"),
            calificacion_mediana=("calif_valida", "median"),
        )
        .rename(columns={"generos": "genero"})
        .sort_values(by=["peliculas", "calificacion_promedio"], ascending=[False, False], na_position="last")
        .reset_index(drop=True)
    )
    return tabla


def top_peliculas(peliculas_df, min_votos=5, top_n=10, ordenar_por="vote_average"):
    """Devuelve las películas mejor posicionadas que cumplen el mínimo de votos."""
    df = limpiar_peliculas(peliculas_df)
    if df.empty:
        return df

    if "vote_count" in df.columns and min_votos > 0:
        df = df[df["vote_count"] >= min_votos]

    cols_orden = [c for c in (ordenar_por, "vote_count", "popularity") if c in df.columns]
    if cols_orden:
        df = df.sort_values(by=cols_orden, ascending=[False] * len(cols_orden))

    return df.head(top_n).reset_index(drop=True)


def ejecutar_pipeline_procesamiento(distritos_df, cines_df, peliculas_df, min_votos_peliculas=5):
    """Ejecuta limpieza, integración y tablas resumen del análisis."""
    peliculas_limpias = limpiar_peliculas(peliculas_df)
    cines_preparados = preparar_cines(cines_df, solo_comerciales=False)
    cines_comerciales = cines_preparados[cines_preparados["es_cine_comercial"]].reset_index(drop=True)

    integrado = integrar_distritos_cines(distritos_df, cines_preparados, solo_comerciales=True)
    distritos_oportunidad = calcular_indice_oportunidad(integrado)

    return {
        "peliculas_limpias": peliculas_limpias,
        "cines_preparados": cines_preparados,
        "cines_comerciales": cines_comerciales,
        "distritos_oportunidad": distritos_oportunidad,
        "resumen_zona": resumen_por_zona(distritos_oportunidad),
        "resumen_cadenas": resumen_cadenas(cines_preparados, solo_comerciales=True),
        "resumen_generos": resumen_generos(peliculas_limpias, min_votos=min_votos_peliculas),
        "top_peliculas": top_peliculas(peliculas_limpias, min_votos=min_votos_peliculas),
    }