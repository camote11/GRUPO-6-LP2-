"""Módulo de visualizaciones del proyecto (Integrante 4).

Genera gráficos estáticos (matplotlib/seaborn) y un mapa interactivo (folium)
para apoyar la elección de distritos y películas de una campaña promocional
en Lima Metropolitana.
"""
from pathlib import Path
import unicodedata

try:
    import folium
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns
except ImportError as exc:
    raise ImportError(
        f"Falta la librería '{exc.name}'. Instala las dependencias con: pip install -r requirements.txt"
    ) from exc

sns.set_theme(style="whitegrid")

# Coordenadas aproximadas (lat, lon) de distritos de Lima Metropolitana como respaldo
# para ubicar el marcador de resumen de cada distrito en el mapa.
COORDENADAS_LIMA = {
    "ATE": (-12.0260, -76.9186),
    "BARRANCO": (-12.1492, -77.0218),
    "BRENA": (-12.0574, -77.0531),
    "CARABAYLLO": (-11.8897, -77.0333),
    "CERCADO DE LIMA": (-12.0464, -77.0428),
    "CHORRILLOS": (-12.1869, -77.0142),
    "COMAS": (-11.9369, -77.0468),
    "EL AGUSTINO": (-12.0431, -76.9998),
    "INDEPENDENCIA": (-11.9901, -77.0545),
    "JESUS MARIA": (-12.0745, -77.0498),
    "LA MOLINA": (-12.0789, -76.9439),
    "LA VICTORIA": (-12.0653, -77.0209),
    "LIMA": (-12.0464, -77.0428),
    "LINCE": (-12.0837, -77.0365),
    "LOS OLIVOS": (-11.9756, -77.0715),
    "LURIGANCHO": (-11.9462, -76.7094),
    "LURIN": (-12.2736, -76.8694),
    "MAGDALENA DEL MAR": (-12.0908, -77.0706),
    "MIRAFLORES": (-12.1211, -77.0293),
    "PUEBLO LIBRE": (-12.0772, -77.0630),
    "PUENTE PIEDRA": (-11.8669, -77.0771),
    "RIMAC": (-12.0294, -77.0358),
    "SAN BORJA": (-12.0970, -76.9992),
    "SAN ISIDRO": (-12.0977, -77.0365),
    "SAN JUAN DE LURIGANCHO": (-11.9888, -76.9997),
    "SAN JUAN DE MIRAFLORES": (-12.1592, -76.9708),
    "SAN LUIS": (-12.0752, -76.9964),
    "SAN MARTIN DE PORRES": (-11.9995, -77.0819),
    "SAN MIGUEL": (-12.0776, -77.0928),
    "SANTA ANITA": (-12.0445, -76.9711),
    "SANTIAGO DE SURCO": (-12.1384, -76.9902),
    "SURQUILLO": (-12.1116, -77.0117),
    "VILLA EL SALVADOR": (-12.2128, -76.9392),
    "VILLA MARIA DEL TRIUNFO": (-12.1620, -76.9355),
}

PALETA_ZONA = {
    "turístico/céntrico": "#264653",
    "no céntrico": "#2a9d8f",
}


def _normalizar_nombre(texto):
    """Convierte un nombre de distrito a mayúsculas sin tildes para cruzar coordenadas."""
    texto = str(texto).strip().upper()
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")


def _guardar_si_corresponde(fig, guardar_en):
    if guardar_en:
        ruta = Path(guardar_en)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(ruta, dpi=150, bbox_inches="tight")


def grafico_oportunidad_distritos(
    distritos_df,
    col_distrito="distrito",
    col_indice="indice_oportunidad",
    col_tipo_zona="tipo_zona",
    top_n=12,
    guardar_en=None,
):
    """Gráfico 1 (Barras horizontales): Distritos ordenados por índice de oportunidad."""
    cols = [col_distrito, col_indice]
    usa_zona = col_tipo_zona in distritos_df.columns
    if usa_zona:
        cols.append(col_tipo_zona)

    datos = (
        distritos_df[cols]
        .dropna(subset=[col_distrito, col_indice])
        .sort_values(col_indice, ascending=False)
        .head(top_n)
    )

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    if usa_zona:
        sns.barplot(
            data=datos,
            x=col_indice,
            y=col_distrito,
            hue=col_tipo_zona,
            palette=PALETA_ZONA,
            dodge=False,
            ax=ax,
        )
        ax.legend(title="Tipo de zona", loc="lower right")
    else:
        sns.barplot(
            data=datos,
            x=col_indice,
            y=col_distrito,
            hue=col_distrito,
            palette="viridis",
            legend=False,
            ax=ax,
        )

    ax.set_title(f"Top {len(datos)} distritos de Lima por índice de oportunidad promocional", pad=12)
    ax.set_xlabel("Índice de oportunidad (puntaje compuesto)")
    ax.set_ylabel("Distrito")

    for p in ax.patches:
        ancho = p.get_width()
        if ancho > 0:
            ax.annotate(
                f"{ancho:.2f}",
                (ancho, p.get_y() + p.get_height() / 2),
                xytext=(5, 0),
                textcoords="offset points",
                va="center",
                fontsize=9,
            )

    plt.tight_layout()
    _guardar_si_corresponde(fig, guardar_en)
    return fig, ax


def grafico_poblacion_vs_cines(
    distritos_df,
    col_distrito="distrito",
    col_poblacion="poblacion",
    col_cines="num_cines",
    col_indice="indice_oportunidad",
    guardar_en=None,
):
    """Gráfico 2 (Dispersión): Relación entre población distrital y cantidad de cines."""
    cols = [col_distrito, col_poblacion, col_cines]
    tiene_indice = col_indice in distritos_df.columns
    if tiene_indice:
        cols.append(col_indice)

    datos = distritos_df[cols].dropna().copy()
    datos["poblacion_miles"] = datos[col_poblacion] / 1_000

    fig, ax = plt.subplots(figsize=(9.5, 6))
    scatter = ax.scatter(
        datos["poblacion_miles"],
        datos[col_cines],
        c=datos[col_indice] if tiene_indice else "#2a9d8f",
        s=120,
        cmap="viridis",
        alpha=0.88,
        edgecolors="black",
        linewidth=0.7,
    )

    if tiene_indice:
        cbar = fig.colorbar(scatter, ax=ax)
        cbar.set_label("Índice de oportunidad (puntaje)")

    # Con la muestra de 12 distritos se etiquetan todos; si hubiera más, solo los destacados
    a_etiquetar = datos if len(datos) <= 15 else pd.concat([
        datos.nlargest(4, "poblacion_miles"),
        datos.nlargest(4, col_cines),
    ]).drop_duplicates(subset=[col_distrito])

    for _, fila in a_etiquetar.iterrows():
        ax.annotate(
            fila[col_distrito],
            (fila["poblacion_miles"], fila[col_cines]),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8.5,
        )

    ax.set_title("Oferta de cines frente a población por distrito en Lima Metropolitana", pad=12)
    ax.set_xlabel("Población distrital (miles de habitantes)")
    ax.set_ylabel("Cantidad de cines registrados en OSM (locales)")
    plt.tight_layout()
    _guardar_si_corresponde(fig, guardar_en)
    return fig, ax


def grafico_distribucion_calificaciones(
    peliculas_df,
    col_calificacion="vote_average",
    col_votos="vote_count",
    min_votos=5,
    guardar_en=None,
):
    """Gráfico 3 (Histograma + Boxplot): Distribución de calificaciones en cartelera TMDB."""
    datos = peliculas_df.copy()
    if col_votos in datos.columns:
        datos = datos[datos[col_votos] >= min_votos]
    valores = datos[col_calificacion].dropna()

    fig, (ax_box, ax_hist) = plt.subplots(
        2, 1, figsize=(9, 5.5), sharex=True, gridspec_kw={"height_ratios": (0.22, 0.78)}
    )

    if valores.empty:
        ax_hist.text(0.5, 0.5, "Sin películas suficientes con el filtro de votos.", ha="center", va="center")
        return fig, (ax_box, ax_hist)

    sns.boxplot(x=valores, ax=ax_box, color="#457b9d")
    ax_box.set(xlabel="")
    ax_box.set_title(
        f"Distribución de calificaciones en cartelera vigente (películas con ≥ {min_votos} votos)",
        pad=10,
    )

    sns.histplot(valores, bins=12, kde=True, ax=ax_hist, color="#2a9d8f")
    mediana = valores.median()
    ax_hist.axvline(mediana, color="#e63946", linestyle="--", linewidth=1.8, label=f"Mediana: {mediana:.2f}")
    ax_hist.set_xlabel("Calificación promedio TMDB (escala 0 a 10 puntos)")
    ax_hist.set_ylabel("Cantidad de películas")
    ax_hist.legend()

    plt.tight_layout()
    _guardar_si_corresponde(fig, guardar_en)
    return fig, (ax_box, ax_hist)


def grafico_generos_cartelera(
    peliculas_df,
    col_generos="generos",
    top_n=10,
    guardar_en=None,
):
    """Gráfico 4 (Barras): Frecuencia de géneros en la cartelera vigente de Perú."""
    serie = peliculas_df[col_generos].dropna()
    serie = serie.apply(
        lambda x: x if isinstance(x, list) else [g.strip() for g in str(x).split(",") if g.strip()]
    )
    conteo = serie.explode().value_counts().head(top_n).reset_index()
    conteo.columns = ["genero", "cantidad"]

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(
        data=conteo,
        x="cantidad",
        y="genero",
        hue="genero",
        palette="mako",
        legend=False,
        ax=ax,
    )
    ax.set_title(f"Top {len(conteo)} géneros más frecuentes en la cartelera vigente (Perú)", pad=12)
    ax.set_xlabel("Cantidad de películas en cartelera")
    ax.set_ylabel("Género cinematográfico")

    for p in ax.patches:
        ancho = p.get_width()
        ax.annotate(
            f"{int(ancho)}",
            (ancho, p.get_y() + p.get_height() / 2),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )

    plt.tight_layout()
    _guardar_si_corresponde(fig, guardar_en)
    return fig, ax


def mapa_oportunidad_lima(
    distritos_df,
    cines_df=None,
    col_distrito="distrito",
    col_poblacion="poblacion",
    col_cines="num_cines",
    col_indice="indice_oportunidad",
    col_tipo_zona="tipo_zona",
    col_lat="lat",
    col_lon="lon",
    guardar_html=None,
):
    """Mapa interactivo (Folium) con capas de oportunidad por distrito y cines reales (OSM)."""
    mapa = folium.Map(location=[-12.07, -77.01], zoom_start=11, tiles="CartoDB positron")

    # Capa 1: Resumen por distrito
    capa_distritos = folium.FeatureGroup(name="Oportunidad por distrito", show=True)
    max_indice = distritos_df[col_indice].max() if col_indice in distritos_df.columns else 1
    max_indice = max_indice if pd.notna(max_indice) and max_indice > 0 else 1

    for _, fila in distritos_df.iterrows():
        nombre = fila[col_distrito]
        if col_lat in distritos_df.columns and col_lon in distritos_df.columns and pd.notna(fila[col_lat]):
            lat, lon = float(fila[col_lat]), float(fila[col_lon])
        else:
            coords = COORDENADAS_LIMA.get(_normalizar_nombre(nombre))
            if coords is None:
                continue
            lat, lon = coords

        indice = float(fila[col_indice]) if col_indice in distritos_df.columns and pd.notna(fila[col_indice]) else 0.0
        ratio = indice / max_indice

        if ratio >= 0.66:
            color = "#2a9d8f"
        elif ratio >= 0.33:
            color = "#e9c46a"
        else:
            color = "#e76f51"

        pob = int(fila[col_poblacion]) if col_poblacion in distritos_df.columns and pd.notna(fila[col_poblacion]) else 0
        cines = int(fila[col_cines]) if col_cines in distritos_df.columns and pd.notna(fila[col_cines]) else 0
        zona = fila[col_tipo_zona] if col_tipo_zona in distritos_df.columns and pd.notna(fila[col_tipo_zona]) else "N/D"

        popup_html = (
            f"<b>{nombre}</b> ({zona})<br>"
            f"Población: {pob:,} hab.<br>"
            f"Cines registrados: {cines}<br>"
            f"Índice de oportunidad: {indice:.2f}"
        )

        folium.CircleMarker(
            location=[lat, lon],
            radius=7 + ratio * 13,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.65,
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{nombre} — Índice: {indice:.2f}",
        ).add_to(capa_distritos)

    capa_distritos.add_to(mapa)

    # Capa 2 (opcional): Ubicación exacta de cada cine desde OpenStreetMap
    if cines_df is not None and not cines_df.empty and {"lat", "lon"}.issubset(cines_df.columns):
        capa_cines = folium.FeatureGroup(name="Cines individuales (OSM)", show=True)
        for _, cine in cines_df.dropna(subset=["lat", "lon"]).iterrows():
            nombre_cine = cine.get("nombre") or "Cine sin nombre"
            cadena = cine.get("cadena") or cine.get("operador") or "No especificada"
            mall = cine.get("mall") or "Local independiente / N/D"
            formato = cine.get("formato") or "Estándar"
            es_comercial = cine.get("es_cine_comercial", True)

            popup_cine = (
                f"<b>{nombre_cine}</b><br>"
                f"Distrito: {cine.get('distrito', 'N/D')}<br>"
                f"Cadena/Operador: {cadena}<br>"
                f"Centro comercial: {mall}<br>"
                f"Formato: {formato}"
            )
            folium.CircleMarker(
                location=[float(cine["lat"]), float(cine["lon"])],
                radius=4.5,
                color="#1d3557" if es_comercial else "#6c757d",
                fill=True,
                fill_color="#1d3557" if es_comercial else "#6c757d",
                fill_opacity=0.9,
                popup=folium.Popup(popup_cine, max_width=250),
                tooltip=f"{nombre_cine} ({cine.get('distrito', '')})",
            ).add_to(capa_cines)
        capa_cines.add_to(mapa)

    folium.LayerControl(collapsed=False).add_to(mapa)

    if guardar_html:
        ruta = Path(guardar_html)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        mapa.save(str(ruta))

    return mapa