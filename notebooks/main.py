"""Ejecuta todo el pipeline de descarga: cines (OSM), poblacion (INEI) y cartelera (TMDB).

Uso (desde la carpeta raiz del proyecto, con el .venv activo):
    py main.py
"""
from src.config import RUTA_DATOS
from src.http_client import ErrorAPI
from src.fetch_cines import ClienteCines
from src.fetch_poblacion import cargar_poblacion
from src.fetch_tmdb import ClienteTMDB
from src.patterns import aplicar_patrones


def guardar(df, nombre):
    RUTA_DATOS.mkdir(parents=True, exist_ok=True)
    ruta = RUTA_DATOS / nombre
    df.to_csv(ruta, index=False, encoding="utf-8-sig")
    print(f"   -> guardado en {ruta}")


def paso_poblacion():
    print("\n[1/3] Poblacion por distrito")
    df = cargar_poblacion()
    print(f"   {len(df)} distritos (origen: {df.attrs.get('origen')})")
    print(df[["distrito", "tipo_zona", "poblacion"]].to_string(index=False))
    guardar(df, "distritos.csv")
    return df


def paso_cines():
    print("\n[2/3] Cines desde OpenStreetMap (puede tardar 1-2 minutos)")
    df = ClienteCines().obtener_cines_df(pausa=5)   # pausa larga: Overpass limita las consultas seguidas
    print(f"   {len(df)} cines encontrados")
    if df.attrs.get("errores"):
        print("   Distritos con error:", df.attrs["errores"])
    if df.attrs.get("sin_cines"):
        print("   Distritos sin cines en OSM:", df.attrs["sin_cines"])
    df = aplicar_patrones(df)          # agrega cadena, mall y formato
    if not df.empty:
        print(df[["nombre", "distrito", "cadena", "mall", "formato"]].head(15).to_string(index=False))
    guardar(df, "cines.csv")
    return df


def paso_tmdb():
    print("\n[3/3] Cartelera de Peru desde TMDB")
    df = ClienteTMDB().obtener_peliculas_df()
    print(f"   {len(df)} peliculas en cartelera")
    print(df[["titulo", "fecha_estreno", "popularity"]].head(10).to_string(index=False))
    out = df.copy()
    out["generos"] = out["generos"].apply(lambda g: ", ".join(g))   # lista -> texto para el CSV
    guardar(out, "peliculas.csv")
    return df


def paso_tests():
    print("\n[0/3] Pruebas automaticas (pytest)")
    import pytest
    codigo = pytest.main(["-q"])      # usa pytest.ini -> carpeta tests/
    print("   Pruebas OK" if codigo == 0 else f"   ATENCION: pytest termino con codigo {int(codigo)}")
    return codigo


if __name__ == "__main__":
    import sys
    if "--sin-tests" not in sys.argv:
        paso_tests()
    resultados = {}
    for nombre, paso in [("poblacion", paso_poblacion), ("cines", paso_cines), ("tmdb", paso_tmdb)]:
        try:
            resultados[nombre] = paso()
        except (ErrorAPI, ValueError) as exc:
            tipo = getattr(exc, "tipo", "error")
            print(f"   ERROR en {nombre} ({tipo}): {exc}")
    print("\nTerminado. Pasos exitosos:", ", ".join(resultados) or "ninguno")
