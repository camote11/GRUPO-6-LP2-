"""Procesamiento e integración de datos del proyecto. Módulo del Integrante 3.
Recibe los datos crudos de TMDB & OpenStreetMap
Inputs: peliculas_df, cines_df, distritos_df.
"""

# Importación de paquetes
import math
import unicodedata
import pandas as pd

# Llama a aplicar_patrones (clasificación de cines)
from src.patterns import aplicar_patrones

# Parámetros del análisis
MIN_VOTOS = 5            # votos mínimos en TMDB para que una calificación cuente
RADIO_DUPLICADO_M = 150  # un cine es igual a otro si tienen mismo nombre y ubicacion en radio de 150
## Categorización de indice
UMBRAL_MEDIA = 15        # índice desde el cual un distrito es prioridad media
UMBRAL_ALTA = 50         # índice desde el cual un distrito es prioridad alta

# Columnas agregadas por aplicar_patrones
COLUMNAS_PATRONES = ["es_cine_comercial", "cadena", "en_centro_comercial", "mall", "formato"]

# Formas verdaderas/falsas en CSV
_VERDADEROS = {"true", "1", "1.0", "si", "sí", "yes", "t"}
_FALSOS = {"false", "0", "0.0", "no", "f", "", "nan", "none"}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _es_nulo(valor):
    # True para None, NaN o pd.NA. Las listas se excluyen.
    if isinstance(valor, (list, tuple, set)):
        return False
    return bool(pd.isna(valor))


def normalizar_clave(texto):
    # Texto sin tildes, en mayúsculas y con espacios simples, para comparar nombres.
    if _es_nulo(texto):
        # Si una parte del df es nula, devuelve caracter vacio.
        return ""
    texto = unicodedata.normalize("NFKD", str(texto))                  # separa cada letra de su tilde
    texto = "".join(c for c in texto if not unicodedata.combining(c))  # verifica marcas combinables con letras y no las almacena
    return " ".join(texto.upper().split())                             # mayúsculas y un solo espacio


def a_booleano(serie, por_defecto=False):
    # Convierte una columna en un booleano real
    def convertir(valor):
        # Si ya es booleano real, lo deja así
        if isinstance(valor, bool):
            return valor
        if _es_nulo(valor):
            return por_defecto
        # Si no es booleano real,  lo vuelve real.
        texto = str(valor).strip().lower()
        if texto in _VERDADEROS:
            return True
        if texto in _FALSOS:
            return False
        return por_defecto
    # Aplica para cada celda de una columna
    return serie.map(convertir).astype(bool)


def a_lista_generos(valor):
    # Convierte el genero de una pelicula a una lista
    if isinstance(valor, (list, tuple)):
        # Si es lista, quita espacios por cada genero, descarta vacios ""
        return [str(g).strip() for g in valor if str(g).strip()]
    if _es_nulo(valor):
        # Si no hay nada, devuelve vacio
        return []
    # Si es texto, lo separa por comas, y borra vacios
    return [g.strip() for g in str(valor).split(",") if g.strip()]


def distancia_m(lat1, lon1, lat2, lon2):
    # Calcula la distancia terrestre entre dos coordenadas (Fórmula de Haversine)
    radio_tierra = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = p2 - p1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * radio_tierra * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# 1. Limpieza
# ---------------------------------------------------------------------------
def limpiar_peliculas(peliculas_df, min_votos=MIN_VOTOS):
    # Quita duplicados, normaliza celdas, agrega calificación confiable  (si tiene almenos min_votos)
    df = peliculas_df.copy()

    # Revisa si existe cada columna, y de ahí limpia
    if "movie_id" in df.columns:
        # Elimina duplicados
        df = df.drop_duplicates(subset="movie_id", keep="first")
    
    if "titulo" in df.columns:
        # Vuelve cada elemento caracter sin espacios extra
        df["titulo"] = df["titulo"].astype(str).str.strip()

    if "idioma_original" in df.columns:
        # Vuelve cada elemento caracter sin espacios extra y en minuscula. 
        df["idioma_original"] = df["idioma_original"].astype(str).str.strip().str.lower()

    if "fecha_estreno" in df.columns:
        # Convierte fechas en tipo fecha
        # errors="coerce" deja como NaT si no es fecha
        df["fecha_estreno"] = pd.to_datetime(df["fecha_estreno"], errors="coerce")

    for col in ("popularity", "vote_average", "vote_count"):
        # Vuelve numerica cada una de las tres columnas (si existen), dejando como NaN celdas
        # que no cumplen
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "vote_count" in df.columns:
        # Datos vacios se vuelven 0, el resto numerico
        df["vote_count"] = df["vote_count"].fillna(0).astype(int)

    if "generos" in df.columns:
        # Vuelve lista cada celda de generos
        df["generos"] = df["generos"].map(a_lista_generos)

    # Si ambas columnas existen...
    if {"vote_average", "vote_count"} <= set(df.columns):
        # Conserva vote_average si se cumple con el mínimo de votos. Caso contrario se vuelve NaN.
        df["calificacion_valida"] = df["vote_average"].where(df["vote_count"] >= min_votos)
        # Rehace el index
    return df.reset_index(drop=True)


def marcar_duplicados_cercanos(cines_df, radio_m=RADIO_DUPLICADO_M):
    # Marca "posible_duplicado" si un cine tiene el mismo nombre que otro a menos de radio_m

    # Renumera indices
    df = cines_df.reset_index(drop=True).copy()

    # Por defecto no hay duplicados
    df["posible_duplicado"] = False

    # Si la tabla esta vacia o no tiene parametros necesitados, se deja igual
    if df.empty or not {"nombre", "lat", "lon"} <= set(df.columns):
        return df

    # Columna auxiliar con nombre normalizado
    df["_nombre"] = df["nombre"].map(normalizar_clave)

    # Descarta cines sin nombre, checa los grupos formados.
    for _, grupo in df[df["_nombre"] != ""].groupby("_nombre"):
        conservados = []  # Guarda los indices originales de de cada cine
        for idx, fila in grupo.iterrows(): # Recorre fila por fila (idx numero de fila)
            es_copia = any(
                distancia_m(fila["lat"], fila["lon"], df.at[j, "lat"], df.at[j, "lon"]) <= radio_m
                for j in conservados
            ) # Devuelve True si el cine actual es copia de algun conservado
            if es_copia:
                # Si es_copia es verdadero, agrega al df que si es copia.
                df.at[idx, "posible_duplicado"] = True
            else:
                conservados.append(idx) # Si no es copia, lo agrega a conservados
    return df.drop(columns="_nombre") # Elimina la columna auxiliar


def limpiar_cines(cines_df, quitar_duplicados_cercanos=False):
    # Cines sin duplicados, coordenadas buenas y columnas listas
    # Como parametro, se puede decidir si mantener o quitar duplicados

    df = cines_df.copy()
    if "osm_id" in df.columns:
        # Quita los duplicados por ID
        df = df.drop_duplicates(subset="osm_id", keep="first")
    
    if "distrito" in df.columns:
        # Para cada fila, si el distrito esta vacio pone "", caso contrario lo normaliza a cadena (sin espacios)
        df["distrito"] = df["distrito"].map(lambda d: "" if _es_nulo(d) else str(d).strip())

    if {"lat", "lon"} <= set(df.columns):
        # Si existen las columnas, vuelve cada elemento en númerico, de no existir el valor, lo deja en NaN
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        # Elimina cines sin ubicación
        df = df.dropna(subset=["lat", "lon"])

    # Si la tabla no pasó por las regex de patterns.py, se aplican aquí
    if "es_cine_comercial" not in df.columns and not df.empty:
        # Elimina patrones a media
        df = aplicar_patrones(df.drop(columns=[c for c in COLUMNAS_PATRONES if c in df.columns]))

    # Asegura que existan todas las columnas que se usaran en plots.py
    if "es_cine_comercial" not in df.columns:
        df["es_cine_comercial"] = True
    if "en_centro_comercial" not in df.columns:
        df["en_centro_comercial"] = False
    df["es_cine_comercial"] = a_booleano(df["es_cine_comercial"])
    df["en_centro_comercial"] = a_booleano(df["en_centro_comercial"])
    for col in ("cadena", "mall", "formato"):
        if col not in df.columns:
            df[col] = None

    # Marca los posibles duplicados
    df = marcar_duplicados_cercanos(df)
    if quitar_duplicados_cercanos: # Elimina si se activa la funcion
        df = df[~df["posible_duplicado"]]
    return df.reset_index(drop=True) # Resetea el index


# ---------------------------------------------------------------------------
# 2. Integración por distrito
# ---------------------------------------------------------------------------
def _cadena_mas_frecuente(cadenas):
    # Devuelve la cadena que más se repite en un distrito, si no existe devuelve 'Sin cadena'
    validas = cadenas.dropna().astype(str).str.strip() # Quita vacios, normaliza sin espacios
    validas = validas[validas != ""] # Elimina valoers sin texto
    return validas.value_counts().index[0] if not validas.empty else "Sin cadena"


def contar_cines_por_distrito(cines_df):
    # Resume la oferta de cada distrito: cuántos cines, cuántos en malls y qué cadenas hay
    columnas = ["_clave", "num_cines", "cines_en_mall", "cadenas_distintas", "cadena_principal"]
    if cines_df.empty or "distrito" not in cines_df.columns:
        # Sin cines devuelve una tabla vacía con las mismas columnas
        return pd.DataFrame(columns=columnas)
    return (
        # Agrega la clave normalizada (_clave) del distrito para agrupar por ella
        cines_df.assign(_clave=cines_df["distrito"].map(normalizar_clave))
        .groupby("_clave", as_index=False)
        .agg(
            num_cines=("_clave", "size"),                       # cantidad de cines
            cines_en_mall=("en_centro_comercial", "sum"),       # Suma booleanos
            cadenas_distintas=("cadena", "nunique"),            # cadenas diferentes (sin vacíos)
            cadena_principal=("cadena", _cadena_mas_frecuente), # cadena mas frecuente
        )
    )


def integrar_distritos_cines(distritos_df, cines_df):
    # Combina la población de cada distrito con información sobre cines
    # cines_df debe estar limpio y filtrado a cines comerciales
    base = distritos_df.copy()
    base["distrito"] = base["distrito"].astype(str).str.strip() # Normaliza distrito
    base["poblacion"] = pd.to_numeric(base["poblacion"], errors="coerce") # Normaliza poblacion

    # La población debe ser un número mayor que 0 (se divide entre ella más adelante)
    if base["poblacion"].isna().any() or (base["poblacion"] <= 0).any():
        raise ValueError("La población de cada distrito debe ser un número positivo.")

    # Clave normalizada: así 'San Isidro' y 'SAN ISIDRO ' coinciden en el merge
    base["_clave"] = base["distrito"].map(normalizar_clave)

    # Si un distrito aparece dos veces, el merge duplicaría filas: mejor detenerse
    repetidos = base.loc[base["_clave"].duplicated(keep=False), "distrito"] # Almacena los distritos con clave duplicada
    if not repetidos.empty:
        raise ValueError(f"Distritos repetidos en la tabla de población: {sorted(set(repetidos))}")

    oferta = contar_cines_por_distrito(cines_df)

    # how="left": se conservan todos los distritos, aunque no tengan cines.
    # validate="one_to_one": verifica que cada distrito esté una sola vez en cada tabla.
    # Los cines de distritos que no están en la tabla quedan fuera (cines_sin_cruce).
    tabla = base.merge(oferta, on="_clave", how="left", validate="one_to_one").drop(columns="_clave")

    # Distritos sin cines: quedan con 0 en vez de NaN
    for col in ("num_cines", "cines_en_mall", "cadenas_distintas"):
        tabla[col] = pd.to_numeric(tabla[col], errors="coerce").fillna(0).astype(int)
    tabla["cadena_principal"] = tabla["cadena_principal"].fillna("Sin oferta")
    return tabla


def cines_sin_cruce(distritos_df, cines_df):
    # Cines cuyo distrito no está en la tabla de población
    if cines_df.empty or "distrito" not in cines_df.columns:
        return cines_df.iloc[0:0].copy()
    claves = set(distritos_df["distrito"].map(normalizar_clave)) # Todos los distritos
    fuera = ~cines_df["distrito"].map(normalizar_clave).isin(claves)  # devuelve los distritos de cines que no estan en la lista de distritos_df
    return cines_df[fuera].reset_index(drop=True)
