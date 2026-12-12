"""Funciones de visualización estática y mapa interactivo para cines y cartelera en Lima."""

from pathlib import Path
import unicodedata

import folium
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="notebook")

COORDENADAS_LIMA = {
    "SAN JUAN DE LURIGANCHO": (-11.9888, -76.9997),
    "ATE": (-12.0260, -76.9186),
    "VILLA EL SALVADOR": (-12.2128, -76.9392),
    "SANTIAGO DE SURCO": (-12.1384, -76.9902),
    "LOS OLIVOS": (-11.9756, -77.0715),
    "SANTA ANITA": (-12.0445, -76.9711),
    "CERCADO DE LIMA": (-12.0464, -77.0428),
    "LA MOLINA": (-12.0789, -76.9439),
    "MIRAFLORES": (-12.1211, -77.0293),
    "SAN BORJA": (-12.0970, -76.9992),
    "BARRANCO": (-12.1492, -77.0218),
    "SAN ISIDRO": (-12.0977, -77.0365),
}


def _normalizar_nombre(texto):
    """Normaliza nombres de distritos eliminando tildes y pasando a mayúsculas."""
    if texto is None or pd.isna(texto):
        return ""
    limpio = str(texto).strip().upper()
    normalizado = unicodedata.normalize("NFKD", limpio)
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def _texto_limpio(valor, defecto="N/D"):
    """Devuelve texto limpio evitando valores nulos o 'nan' en etiquetas y popups."""
    if valor is None or pd.isna(valor):
        return defecto
    texto = str(valor).strip()
    return texto if texto and texto.lower() != "nan" else defecto


def _guardar_figura(fig, guardar_en):
    if guardar_en:
        ruta = Path(guardar_en)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(ruta, dpi=150, bbox_inches="tight")


def grafico_oportunidad_distritos(
    df,
    top_n=12,
    col_distrito="distrito",
    col_indice="indice_oportunidad",
    guardar_en=None,
):
    """Gráfico de barras horizontales con el ranking del índice de oportunidad."""
    datos = df.sort_values(col_indice, ascending=False).head(top_n).copy()
    datos = datos.iloc[::-1]

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    colores = sns.color_palette("viridis", n_colors=len(datos))

    barras = ax.barh(datos[col_distrito], datos[col_indice], color=colores, edgecolor="#333333", linewidth=0.5)

    max_val = float(datos[col_indice].max()) if not datos.empty else 100.0
    ax.set_xlim(0, max_val * 1.15 if max_val > 0 else 100)

    for barra, valor in zip(barras, datos[col_indice]):
        ax.text(
            barra.get_width() + max_val * 0.015,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:.2f}",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color="#222222",
        )

    ax.set_title("Índice de oportunidad por distrito en Lima Metropolitana", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Índice de oportunidad (0 a 100)", fontsize=10)
    ax.set_ylabel("")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    _guardar_figura(fig, guardar_en)
    return fig, ax


def grafico_poblacion_vs_cines(
    df,
    col_distrito="distrito",
    col_poblacion="poblacion",
    col_cines="num_cines",
    col_indice="indice_oportunidad",
    guardar_en=None,
):
    """Gráfico de dispersión comparando población distrital frente a cantidad de cines."""
    datos = df.copy()
    pob_miles = datos[col_poblacion] / 1_000.0

    fig, ax = plt.subplots(figsize=(9.5, 6.0))
    dispersion = ax.scatter(
        pob_miles,
        datos[col_cines],
        c=datos[col_indice],
        s=90 + datos[col_indice] * 2.2,
        cmap="YlOrRd",
        alpha=0.85,
        edgecolors="#222222",
        linewidth=0.8,
        zorder=3,
    )

    cbar = fig.colorbar(dispersion, ax=ax, pad=0.02)
    cbar.set_label("Índice de oportunidad", fontsize=10)

    # Desplazamientos suaves para reducir superposición de etiquetas cercanas
    for _, fila in datos.iterrows():
        x = fila[col_poblacion] / 1_000.0
        y = fila[col_cines]
        nombre = str(fila[col_distrito])
        offset_y = 7
        offset_x = 6
        if nombre == "Santiago de Surco":
            offset_y = 9
        elif nombre == "Los Olivos":
            offset_y = -13
        elif nombre == "San Borja":
            offset_y = 8
        elif nombre == "La Molina":
            offset_y = -13
        elif nombre == "San Juan de Lurigancho":
            offset_x = -85
            offset_y = 10

        ax.annotate(
            nombre,
            xy=(x, y),
            xytext=(offset_x, offset_y),
            textcoords="offset points",
            fontsize=8.5,
            color="#222222",
        )

    ax.set_title("Población distrital vs. oferta de cines comerciales", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Población distrital (miles de habitantes)", fontsize=10)
    ax.set_ylabel("Número de cines comerciales registrados", fontsize=10)
    ax.yaxis.set_major_locator(mtick.MaxNLocator(integer=True))
    ax.set_ylim(0, max(float(datos[col_cines].max()) + 1.2, 6))
    ax.set_xlim(0, float(pob_miles.max()) * 1.12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    _guardar_figura(fig, guardar_en)
    return fig, ax


def grafico_distribucion_calificaciones(
    df_peliculas,
    min_votos=5,
    col_calificacion="vote_average",
    col_votos="vote_count",
    guardar_en=None,
):
    """Histograma y diagrama de caja de calificaciones TMDB (filtrando mínimo de votos)."""
    datos = df_peliculas.copy()
    if col_votos in datos.columns and min_votos > 0:
        datos = datos[pd.to_numeric(datos[col_votos], errors="coerce").fillna(0) >= min_votos]

    calificaciones = pd.to_numeric(datos[col_calificacion], errors="coerce").dropna()

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(9.0, 5.5),
        gridspec_kw={"height_ratios": [3.5, 1.0]},
        sharex=True,
    )

    if not calificaciones.empty:
        mediana = float(calificaciones.median())
        promedio = float(calificaciones.mean())

        sns.histplot(calificaciones, bins=10, kde=True, color="#2a9d8f", edgecolor="#ffffff", ax=axes[0])
        axes[0].axvline(mediana, color="#e76f51", linestyle="--", linewidth=1.8, label=f"Mediana: {mediana:.2f}")
        axes[0].axvline(promedio, color="#264653", linestyle=":", linewidth=1.8, label=f"Promedio: {promedio:.2f}")
        axes[0].legend(frameon=True)

        sns.boxplot(x=calificaciones, color="#8ecae6", ax=axes[1], width=0.5)
    else:
        axes[0].text(0.5, 0.5, "Sin calificaciones suficientes", ha="center", va="center", transform=axes[0].transAxes)

    axes[0].set_title(
        f"Distribución de calificaciones en cartelera TMDB (películas con ≥ {min_votos} votos)",
        fontsize=12.5,
        fontweight="bold",
        pad=10,
    )
    axes[0].set_ylabel("Cantidad de películas", fontsize=10)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)

    axes[1].set_xlabel("Calificación promedio TMDB (0 a 10)", fontsize=10)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)

    fig.tight_layout()
    _guardar_figura(fig, guardar_en)
    return fig, axes


def grafico_generos_cartelera(
    df_peliculas,
    top_n=10,
    col_generos="generos",
    guardar_en=None,
):
    """Gráfico de barras horizontales con los géneros más frecuentes en cartelera."""
    serie = df_peliculas[col_generos].dropna().apply(
        lambda x: x if isinstance(x, list) else [g.strip() for g in str(x).split(",") if g.strip()]
    )
    conteo = serie.explode().value_counts().head(top_n)
    conteo = conteo.iloc[::-1]

    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    colores = sns.color_palette("crest", n_colors=len(conteo))
    barras = ax.barh(conteo.index, conteo.values, color=colores, edgecolor="#333333", linewidth=0.5)

    max_val = int(conteo.max()) if not conteo.empty else 10
    ax.set_xlim(0, max_val * 1.15)

    for barra, valor in zip(barras, conteo.values):
        ax.text(
            barra.get_width() + max_val * 0.015,
            barra.get_y() + barra.get_height() / 2,
            f"{int(valor)}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#222222",
        )

    ax.set_title(f"Top {len(conteo)} géneros más frecuentes en la cartelera vigente (TMDB)", fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("Cantidad de películas", fontsize=10)
    ax.set_ylabel("")
    ax.xaxis.set_major_locator(mtick.MaxNLocator(integer=True))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    _guardar_figura(fig, guardar_en)
    return fig, ax


def mapa_oportunidad_lima(
    df_distritos,
    cines_df=None,
    col_distrito="distrito",
    col_poblacion="poblacion",
    col_cines="num_cines",
    col_indice="indice_oportunidad",
    guardar_html=None,
):
    """Mapa interactivo con índice de oportunidad distrital y capa opcional de cines."""
    mapa = folium.Map(
        location=[-12.07, -77.01],
        zoom_start=11,
        tiles="OpenStreetMap",
    )

    capa_distritos = folium.FeatureGroup(name="Oportunidad por distrito")
    max_indice = float(df_distritos[col_indice].max()) if not df_distritos.empty else 0.0

    for _, fila in df_distritos.iterrows():
        distrito = str(fila[col_distrito])
        clave = _normalizar_nombre(distrito)
        if clave not in COORDENADAS_LIMA:
            continue

        lat, lon = COORDENADAS_LIMA[clave]
        indice = float(fila[col_indice])
        poblacion = int(fila[col_poblacion])
        num_cines = int(fila[col_cines])
        zona = _texto_limpio(fila.get("tipo_zona"), defecto="")
        zona_txt = f" ({zona})" if zona else ""

        if indice >= 66:
            color = "#2a9d8f"
        elif indice >= 33:
            color = "#e9c46a"
        else:
            color = "#e76f51"

        ratio = indice / max_indice if max_indice > 0 else 0.0
        radio = 7 + ratio * 13

        popup_html = (
            f"<b>{distrito}</b>{zona_txt}<br>"
            f"Población: {poblacion:,} hab.<br>"
            f"Cines registrados: {num_cines}<br>"
            f"Índice de oportunidad: {indice:.2f}"
        )

        folium.CircleMarker(
            location=[lat, lon],
            radius=radio,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.65,
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{distrito} — Índice: {indice:.2f}",
        ).add_to(capa_distritos)

    capa_distritos.add_to(mapa)

    if cines_df is not None and not cines_df.empty:
        capa_cines = folium.FeatureGroup(name="Cines individuales (OSM)")
        for _, fila in cines_df.iterrows():
            lat, lon = fila.get("lat"), fila.get("lon")
            if pd.isna(lat) or pd.isna(lon):
                continue

            nombre_txt = _texto_limpio(fila.get("nombre"), defecto="Cine sin nombre")
            distrito_txt = _texto_limpio(fila.get("distrito"), defecto="N/D")
            cadena_txt = _texto_limpio(fila.get("cadena"), defecto="")
            if not cadena_txt:
                cadena_txt = _texto_limpio(fila.get("operador"), defecto="Independiente / N/D")
            mall_txt = _texto_limpio(fila.get("mall"), defecto="Local independiente / N/D")
            formato_txt = _texto_limpio(fila.get("formato"), defecto="Estándar")

            popup_cine = (
                f"<b>{nombre_txt}</b><br>"
                f"Distrito: {distrito_txt}<br>"
                f"Cadena/Operador: {cadena_txt}<br>"
                f"Centro comercial: {mall_txt}<br>"
                f"Formato: {formato_txt}"
            )

            folium.CircleMarker(
                location=[float(lat), float(lon)],
                radius=4.5,
                color="#1d3557",
                fill=True,
                fill_color="#1d3557",
                fill_opacity=0.9,
                popup=folium.Popup(popup_cine, max_width=250),
                tooltip=f"{nombre_txt} ({distrito_txt})",
            ).add_to(capa_cines)

        capa_cines.add_to(mapa)

    folium.LayerControl(collapsed=False).add_to(mapa)

    if guardar_html:
        ruta = Path(guardar_html)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        mapa.save(str(ruta))

    return mapa