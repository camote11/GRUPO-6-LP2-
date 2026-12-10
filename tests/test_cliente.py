"""Pruebas del cliente HTTP y de TMDB. No usan internet: se simula la respuesta de la API.
Para correrlas, desde la carpeta del proyecto:  pytest"""
import json
import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))   # para poder importar src
from src.http_client import ErrorAPI
from src.fetch_tmdb import COLUMNAS_PELICULAS, ClienteTMDB


class RespuestaFalsa:
    def __init__(self, codigo=200, cuerpo=None, texto=None):
        self.status_code = codigo
        self._cuerpo = cuerpo
        self.text = texto if texto is not None else json.dumps(cuerpo)

    def json(self):
        if self._cuerpo is None:
            raise ValueError("no es json")
        return self._cuerpo


class SesionFalsa:
    """Devuelve (o lanza) lo que haya en la lista 'guion', en orden."""
    def __init__(self, guion):
        self.guion = list(guion)
        self.llamadas = 0

    def get(self, *args, **kwargs):
        self.llamadas += 1
        item = self.guion.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def crear_cliente(guion, carpeta=None):
    sesion = SesionFalsa(guion)
    cliente = ClienteTMDB(token="token_de_prueba", sesion=sesion, espera=0, guardar_en=carpeta)
    return cliente, sesion


BIEN = RespuestaFalsa(200, {"results": [{"id": 1}], "total_pages": 1})


def tipo_error(funcion):
    """Ejecuta la función y devuelve el 'tipo' del ErrorAPI que lanza."""
    with pytest.raises(ErrorAPI) as e:
        funcion()
    return e.value.tipo


def test_consulta_correcta_guarda_meta_sin_token(tmp_path):
    cliente, _ = crear_cliente([BIEN], tmp_path)
    cliente.get_json("/x", {"region": "PE"}, "prueba")
    meta = json.loads((tmp_path / "prueba_meta.json").read_text(encoding="utf-8"))
    assert meta["fuente"].startswith("https://api.themoviedb.org")
    assert meta["fecha_consulta"] != ""
    assert meta["parametros"] == {"region": "PE"}
    assert "token_de_prueba" not in json.dumps(meta)


def test_sin_conexion_reintenta_y_falla():
    cliente, sesion = crear_cliente([requests.exceptions.ConnectionError("x")] * 3)
    assert tipo_error(lambda: cliente.get_json("/x")) == "conexion"
    assert sesion.llamadas == 3


def test_timeout_y_luego_funciona():
    cliente, sesion = crear_cliente([requests.exceptions.Timeout("t"), BIEN])
    assert cliente.get_json("/x")["results"]
    assert sesion.llamadas == 2


def test_error_503_reintenta_y_se_recupera():
    cliente, sesion = crear_cliente([RespuestaFalsa(503, texto="ocupado"), BIEN])
    assert cliente.get_json("/x")
    assert sesion.llamadas == 2


def test_error_500_persistente():
    cliente, _ = crear_cliente([RespuestaFalsa(500, texto="falla")] * 3)
    assert tipo_error(lambda: cliente.get_json("/x")) == "http"


def test_401_credenciales():
    cliente, _ = crear_cliente([RespuestaFalsa(401, texto="token malo")])
    assert tipo_error(lambda: cliente.get_json("/x")) == "credenciales"


@pytest.mark.parametrize("codigo", [400, 404, 422])
def test_parametros_rechazados(codigo):
    cliente, _ = crear_cliente([RespuestaFalsa(codigo, texto="no")])
    assert tipo_error(lambda: cliente.get_json("/x")) == "parametros"


def test_otro_codigo_http():
    cliente, _ = crear_cliente([RespuestaFalsa(418, texto="otro")])
    assert tipo_error(lambda: cliente.get_json("/x")) == "http"


def test_respuesta_no_es_json():
    cliente, _ = crear_cliente([RespuestaFalsa(200, cuerpo=None, texto="<html>")])
    assert tipo_error(lambda: cliente.get_json("/x")) == "estructura"


def test_respuesta_vacia():
    cliente, _ = crear_cliente([RespuestaFalsa(200, {"results": []})])
    assert tipo_error(lambda: cliente.get_json("/x")) == "vacia"


def test_estructura_inesperada():
    cliente, _ = crear_cliente([RespuestaFalsa(200, {"otra_cosa": 1})])
    assert tipo_error(lambda: cliente.get_json("/x")) == "estructura"


def test_region_invalida_no_hace_consulta():
    cliente, sesion = crear_cliente([BIEN])
    assert tipo_error(lambda: cliente.obtener_cartelera(region="peru")) == "parametros"
    assert sesion.llamadas == 0


def test_max_paginas_invalido():
    cliente, _ = crear_cliente([BIEN])
    assert tipo_error(lambda: cliente.obtener_cartelera(max_paginas=0)) == "parametros"


def test_cartelera_con_dos_paginas():
    p1 = RespuestaFalsa(200, {"results": [{"id": 1}], "total_pages": 2})
    p2 = RespuestaFalsa(200, {"results": [{"id": 2}], "total_pages": 2})
    cliente, sesion = crear_cliente([p1, p2])
    peliculas = cliente.obtener_cartelera(max_paginas=5)
    assert [p["id"] for p in peliculas] == [1, 2]
    assert sesion.llamadas == 2


def test_generos():
    cliente, _ = crear_cliente([RespuestaFalsa(200, {"genres": [{"id": 28, "name": "Acción"}]})])
    assert cliente.obtener_generos() == {28: "Acción"}


def test_peliculas_df_con_generos_con_nombre():
    generos = RespuestaFalsa(200, {"genres": [{"id": 28, "name": "Acción"}, {"id": 35, "name": "Comedia"}]})
    cartelera = RespuestaFalsa(200, {"total_pages": 1, "results": [
        {"id": 1, "title": "Peli A", "release_date": "2026-11-20", "genre_ids": [28, 35],
         "popularity": 10.5, "vote_average": 7.1, "vote_count": 50, "original_language": "en"},
        {"id": 2, "title": "Peli B", "release_date": "", "genre_ids": [999],
         "popularity": 3.0, "vote_average": 5.0, "vote_count": 2, "original_language": "es"},
    ]})
    cliente, _ = crear_cliente([generos, cartelera])
    df = cliente.obtener_peliculas_df()
    assert list(df.columns) == COLUMNAS_PELICULAS
    assert len(df) == 2
    assert df.loc[0, "generos"] == ["Acción", "Comedia"]       # ids convertidos a nombres
    assert df.loc[1, "generos"] == ["Desconocido"]             # id que no está en la lista
    assert df.loc[1, "fecha_estreno"] == ""                    # NO se limpia aquí
    assert df["fecha_consulta"].notna().all()
