import json

import pytest
import requests

from src import fetch_cines, fetch_poblacion
from src.fetch_cines import ClienteCines, construir_query
from src.http_client import ErrorAPI


class Resp:
    def __init__(self, status=200, datos=None, texto=""):
        self.status_code, self._d, self.text = status, datos, texto

    def json(self):
        if self._d is None:
            raise ValueError("no es JSON")
        return self._d


class Sesion:
    """Sesión falsa: `guion` es una lista de respuestas/excepciones o una función(url, params)."""

    def __init__(self, guion):
        self.guion, self.llamadas = guion, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.llamadas.append((url, params))
        item = self.guion(url, params) if callable(self.guion) else self.guion[min(len(self.llamadas) - 1, len(self.guion) - 1)]
        if isinstance(item, Exception):
            raise item
        return item


def cine(i, nombre="Cinemark Real Plaza", **extra):
    return {"type": "node", "id": i, "lat": -12.1, "lon": -77.0,
            "tags": {"amenity": "cinema", "name": nombre, **extra}}


REL = {"type": "relation", "id": 1, "center": {"lat": -12.1, "lon": -77.0},
       "tags": {"boundary": "administrative", "name": "X"}}


def cliente(guion, tmp_path, **kw):
    return ClienteCines(sesion=Sesion(guion), espera=0, intentos=2, guardar_en=tmp_path, **kw)


def test_query_valida_y_rechaza_inyeccion():
    q = construir_query(("Santiago de Surco", "Surco"))
    assert "Santiago de Surco|Surco" in q and "rel(pivot.d)" in q and q.strip().endswith("out center tags;")
    with pytest.raises(ErrorAPI) as e:
        construir_query(('Ate"; out;',))
    assert e.value.tipo == "parametros"


def test_cines_df_contrato_y_metadatos(tmp_path):
    datos = {"elements": [REL, cine(10, screen="8 salas"), {"type": "way", "id": 20, "center": {"lat": -12.0, "lon": -77.1},
                                                             "tags": {"amenity": "cinema", "brand": "UVK", "addr:street": "Av. X", "addr:housenumber": "5"}}]}
    c = cliente([Resp(200, datos)], tmp_path)
    df = c.cines_de_distrito("Ate", ("Ate",))
    assert list(df.columns) == fetch_cines.COLUMNAS_CINES and len(df) == 2
    assert set(df["osm_id"]) == {"node/10", "way/20"}
    assert df.loc[df.osm_id == "node/10", "pantallas"].iloc[0] == 8
    assert (df["fuente"] == fetch_cines.FUENTE).all() and json.loads(df["parametros"].iloc[0])["distrito"] == "Ate"
    assert (tmp_path / "overpass_cines_ate_meta.json").exists()   # metadatos de ClienteAPI (I1)


def test_distrito_con_cero_cines_no_es_error(tmp_path):
    c = cliente([Resp(200, {"elements": [REL]})], tmp_path)
    assert c.cines_de_distrito("Barranco", ("Barranco",)).empty


def test_distrito_inexistente_es_vacia(tmp_path):
    c = cliente([Resp(200, {"elements": []})], tmp_path)
    with pytest.raises(ErrorAPI) as e:
        c.cines_de_distrito("Nada", ("Nada",))
    assert e.value.tipo == "vacia"


def test_estructura_inesperada(tmp_path):
    with pytest.raises(ErrorAPI) as e:
        cliente([Resp(200, {"otra": 1})], tmp_path).cines_de_distrito("Ate", ("Ate",))
    assert e.value.tipo == "estructura"


def test_usa_servidor_de_respaldo(tmp_path):
    def guion(url, params):
        return requests.exceptions.ConnectionError("caído") if "overpass-api.de" in url else Resp(200, {"elements": [REL, cine(1)]})
    c = cliente(guion, tmp_path)
    assert len(c.cines_de_distrito("Ate", ("Ate",))) == 1
    assert "kumi" in json.loads(c.cines_de_distrito("Ate", ("Ate",))["parametros"].iloc[0])["endpoint"]


def test_un_distrito_caido_no_tumba_a_los_demas(tmp_path):
    def guion(url, params):
        if "Barranco" in params["data"]:
            return requests.exceptions.ConnectionError("reset")
        return Resp(200, {"elements": [REL, cine(abs(hash(params["data"])) % 10**6)]})
    c = cliente(guion, tmp_path)
    dist = {k: fetch_cines.DISTRITOS[k] for k in ("Barranco", "Ate", "Miraflores")}
    df = c.obtener_cines_df(dist, pausa=0)
    assert list(df.attrs["errores"]) == ["Barranco"] and set(df["distrito"]) == {"Ate", "Miraflores"}


def test_zona_lima_metropolitana_es_el_valor_por_defecto(tmp_path):
    c = cliente(lambda url, params: Resp(200, {"elements": [REL, cine(abs(hash(params["data"])) % 10**6)]}), tmp_path)
    df = c.obtener_cines_df(pausa=0)
    assert set(df["distrito"]) == set(fetch_cines.DISTRITOS)
    assert json.loads(df["parametros"].iloc[0])["zona"] == "Lima Metropolitana"


def test_zona_un_solo_distrito_y_zona_invalida(tmp_path):
    c = cliente(lambda url, params: Resp(200, {"elements": [REL, cine(7)]}), tmp_path)
    assert set(c.obtener_cines_df("Ate", pausa=0)["distrito"]) == {"Ate"}
    with pytest.raises(ErrorAPI) as e:
        fetch_cines.seleccionar_distritos("Narnia")
    assert e.value.tipo == "parametros"


def test_todos_fallan(tmp_path):
    c = cliente([requests.exceptions.ConnectionError("x")], tmp_path)
    with pytest.raises(ErrorAPI) as e:
        c.obtener_cines_df({"Ate": fetch_cines.DISTRITOS["Ate"]}, pausa=0)
    assert e.value.tipo == "conexion"


def test_poblacion_respaldo(tmp_path):
    df = fetch_poblacion.cargar_poblacion(ruta=tmp_path / "no_existe.csv")
    assert list(df.columns) == fetch_poblacion.COLUMNAS_DISTRITOS and len(df) == len(fetch_cines.DISTRITOS)
    assert (df["poblacion"] > 0).all() and set(df["tipo_zona"]) == {"turístico/céntrico", "no céntrico"}
    assert df["fuente"].str.contains("respaldo").all()


def test_poblacion_csv_roundtrip_y_errores(tmp_path):
    ruta = fetch_poblacion.guardar_csv_respaldo(tmp_path / "p.csv")
    assert len(fetch_poblacion.cargar_poblacion(ruta=ruta)) == len(fetch_cines.DISTRITOS)
    malo = tmp_path / "m.csv"
    malo.write_text("distrito,poblacion,anio,fuente_dato\nAte,-5,2017,x\n", encoding="utf-8")
    with pytest.raises(ErrorAPI) as e:
        fetch_poblacion.cargar_poblacion(ruta=malo)
    assert e.value.tipo == "estructura"
    incompleto = tmp_path / "i.csv"
    incompleto.write_text("distrito,poblacion,anio,fuente_dato\nAte,100,2017,x\n", encoding="utf-8")
    with pytest.raises(ErrorAPI) as e:
        fetch_poblacion.cargar_poblacion(ruta=incompleto)
    assert e.value.tipo == "vacia"