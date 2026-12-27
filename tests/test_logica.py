"""Pruebas de la lógica del buscador, sin conexión a internet.

Corren en GitHub Actions en cada cambio (workflow "Pruebas").
"""
import json
from datetime import date

import pytest

import buscador.__main__ as m
from buscador import salud, sitios, vigilancia
from buscador.comun import Aviso, detalle_desde_texto


@pytest.fixture
def cfg():
    return m.cargar_config()


class R:
    def __init__(self, text="", js=None, status=200):
        self.text, self._js, self.status_code = text, js, status

    def json(self):
        return self._js

    def raise_for_status(self):
        pass


# ------------------------------------------------------------------ detalle
@pytest.mark.parametrize(
    "texto,clave,esperado",
    [
        ("Tecnólogo Médico Turno 7x7 Calama", "jornada", "Turno 7x7"),
        ("TM Imagenología (reemplazo)", "contrato", "Reemplazo"),
        ("TM part time $ 1.200.000 a $1.500.000", "renta", "$ 1.200.000 a $1.500.000"),
        ("Jornada completa, contrato indefinido", "contrato", "Indefinido"),
    ],
)
def test_detalle(texto, clave, esperado):
    assert detalle_desde_texto(texto)[clave] == esperado


# ------------------------------------------------------- fecha publicación
@pytest.mark.parametrize(
    "texto,horas",
    [
        ("Hace 11 horas", 11), ("Hace 3 días", 72), ("Publicado hace 2 días", 48), ("3 days ago", 72),
        ("Hoy", 0), ("Más de 30 días", 31 * 24),
    ],
)
def test_fecha_relativa(texto, horas):
    from datetime import datetime, timezone
    from buscador.comun import fecha_publicacion

    ahora = datetime(2026, 10, 29, 18, 0, tzinfo=timezone.utc)
    assert round((ahora - fecha_publicacion(texto, ahora)).total_seconds() / 3600) == horas


def test_fecha_absoluta():
    from datetime import datetime, timezone
    from buscador.comun import fecha_publicacion as f

    ahora = datetime(2026, 10, 29, 18, 0, tzinfo=timezone.utc)
    assert f("2026-10-28", ahora).date().isoformat() == "2026-10-28"
    assert f("2026-10-13 11:37", ahora).hour == 11
    assert f("20-10-2026", ahora).day == 20
    assert f("13 de octubre", ahora).date().isoformat() == "2026-10-13"
    assert f("28 de diciembre", ahora).year == 2025  # sin año y en el futuro: año anterior
    assert f("", ahora) is None and f("Destacado", ahora) is None


# ------------------------------------------------------------ sin tildes
def test_variantes_sin_tildes(cfg):
    assert m.sin_tildes("tecnólogo médico imagenología") == "tecnologo medico imagenologia"
    assert m.sin_tildes("Ñuble año") == "Ñuble año"
    pc = m.palabras_para("computrabajo", cfg)
    assert "tecnologo medico resonancia" in pc and "tecnólogo médico resonancia" in pc
    assert pc.count("especialista de aplicaciones") == 1  # sin tildes no se duplica
    assert m.palabras_para("linkedin", cfg) == cfg["palabras_clave"]


# ------------------------------------------------------------ perfil y zona
@pytest.mark.parametrize(
    "titulo,ubic,empresa,esperado",
    [
        ("Tecnólogo Médico Resonancia Magnética", "Talca, Maule", "", 3),
        ("TM RMN 1.5T", "Talca", "", 3),
        ("Tecnólogo médico TC", "Colina", "", 2),
        ("Application Specialist MR", "Santiago", "Siemens Healthineers", 3),
        ("Especialista de Aplicaciones", "Santiago", "GE HealthCare", 2),
        ("Especialista de Aplicaciones SAP", "Santiago", "Accenture", 0),
        ("Tecnólogo Médico Imagenología", "Antofagasta", "", 0),
        ("Tecnólogo médico imagenología para Calama", "", "", 0),
        ("TENS Imagenología", "Talca", "", 0),
        ("Tecnólogo médico UCI intensivo", "Talca", "", 2),
        ("Tecnólogo Médico Oftalmología", "Talca", "", 0),
        ("Vendedor", "Temuco", "", 0),
        ("TM Radiología", "Valdivia, Los Ríos", "", 2),
        ("Tecnólogo Médico Imagenología", "4,2", "", 2),
        ("KINESIOLOGOS (LAMPA, COLINA Y CHICUREO) RM SECTOR NORTE", "Santiago", "", 0),
        ("Tecnólogo/a Médico Livsalud", "Santiago", "", 2),
        ("Tecnólogo(a) Médico(a) – Pabellón", "Talca", "", 2),
        ("Tecnólogo Médico RM Sector Oriente", "Santiago", "", 2),
    ],
)
def test_evaluar(cfg, titulo, ubic, empresa, esperado):
    assert m.evaluar(titulo, ubic, empresa, cfg) == esperado


# --------------------------------------------------------------- duplicados
def test_duplicados_entre_sitios():
    h = {
        "1": {"id": "1", "sitio": "computrabajo", "titulo": "Tecnólogo/a Médico/a Scanner", "empresa": "Adecco Chile", "encontrado": "1", "url": "u1"},
        "2": {"id": "2", "sitio": "trabajando", "titulo": "Tecnólogo Médico Scanner", "empresa": "ADECCO", "encontrado": "2", "url": "u2", "renta": "$1"},
        "3": {"id": "3", "sitio": "linkedin", "titulo": "Tecnólogo Médico Scanner", "empresa": "Confidencial", "encontrado": "3", "url": "u3"},
    }
    m.agrupar_duplicados(h)
    assert h["2"]["duplicado_de"] == "1"
    assert h["1"]["tambien_en"] == [{"sitio": "trabajando", "url": "u2"}]
    assert h["1"]["renta"] == "$1"
    assert "duplicado_de" not in h["3"]  # sin empresa conocida no se agrupa


def test_vigencia():
    t = "2026-10-29T18:00:00+00:00"
    h = {
        "a": {"sitio": "x", "visto_ultima_vez": "2026-10-24T18:00:00+00:00"},
        "b": {"sitio": "x", "visto_ultima_vez": t, "cierre": "2026-10-01"},
        "c": {"sitio": "caido", "visto_ultima_vez": "2026-10-01T18:00:00+00:00"},
    }
    m.marcar_vigencia(h, {"x": {"resultados": 3}, "caido": {"resultados": 0}}, t)
    assert (h["a"]["vigencia"], h["a"]["dias_sin_ver"]) == ("sin_ver", 5)
    assert h["b"]["vigencia"] == "cerrado"
    assert h["c"]["vigencia"] == "vigente"  # si el sitio falló, no se marca


# -------------------------------------------------------------------- salud
def test_salud_abre_y_cierra(tmp_path):
    ruta = tmp_path / "salud.json"
    falla = {"x": {"nombre": "Sitio X", "resultados": 0, "errores": ["HTTPError 403"]}}
    assert salud.revisar(ruta, falla, "2026-10-29T10:00:00+00:00") == []
    acc = salud.revisar(ruta, falla, "2026-10-30T11:00:00+00:00")
    assert [a["accion"] for a in acc] == ["abrir"] and "403" in acc[0]["cuerpo"]
    assert salud.revisar(ruta, falla, "2026-10-30T12:00:00+00:00") == []  # no repite
    acc = salud.revisar(ruta, {"x": {"nombre": "Sitio X", "resultados": 4}}, "2026-10-30T13:00:00+00:00")
    assert [a["accion"] for a in acc] == ["cerrar"]


# --------------------------------------------------------------- vigilancia
def test_vigilancia(tmp_path, monkeypatch):
    paginas = {"v1": "<html><body><main>Cargo: Secretaria</main><nav>Menú</nav></body></html>",
               "v2": "<html><body><main>Cargo: Secretaria<br>Cargo: Tecnólogo Médico RM</main></body></html>"}
    actual = {"v": "v1"}
    monkeypatch.setattr(vigilancia, "obtener", lambda s, u, **k: R(paginas[actual["v"]]))
    monkeypatch.setattr(vigilancia, "_permitido", lambda s, u, c: True)
    ruta, pg = tmp_path / "vig.json", [{"nombre": "Clínica", "url": "https://c.cl/empleos", "selector": "main"}]
    _, acc = vigilancia.revisar(None, pg, ruta, "2026-10-29T10:00:00+00:00")
    assert acc == []  # la primera vez solo guarda la base
    actual["v"] = "v2"
    resumen, acc = vigilancia.revisar(None, pg, ruta, "2026-10-29T11:00:00+00:00")
    assert len(acc) == 1 and "Tecnólogo Médico RM" in acc[0]["cuerpo"]
    assert resumen[0]["cambiado"] == "2026-10-29T11:00:00+00:00"


# ----------------------------------------------------------------- lectores
def test_computrabajo(monkeypatch):
    html = """<article class="box_offer"><h2><a class="js-o-link" href="/ofertas-de-trabajo/oferta-de-trabajo-de-tm-X#lc">TM RM</a></h2>
    <p class="dFlex"><a offer-grid-article-company-url>Manpower Chile</a><span class="mr10">4,2</span></p>
    <p class="fs16"><span class="mr10">Talca, Maule</span></p><p class="fs13 fc_aux">Hace 3 horas</p></article>"""
    monkeypatch.setattr(sitios, "obtener", lambda s, u, **k: R(html))
    av = sitios.computrabajo(None, "x")[0]
    assert (av.empresa, av.ubicacion) == ("Manpower Chile", "Talca, Maule")
    assert av.url.endswith("oferta-de-trabajo-de-tm-X")


def test_chiletrabajos_fecha(monkeypatch):
    html = """<div class="job-item"><h2 class="title"><a href="https://www.chiletrabajos.cl/trabajo/tm-3921092">Tecnologo Medico</a></h2>
    <h3 class="meta"> Novamedical chile, <a href="/ciudad/santiago.html">Santiago</a></h3>
    <h3 class="meta"><a href="#"><i class="far fa-calendar"></i> 27 de  Octubre de 2026</a></h3></div>"""
    monkeypatch.setattr(sitios, "obtener", lambda s, u, **k: R(html))
    av = sitios.chiletrabajos(None, "x")[0]
    assert (av.empresa, av.ubicacion, av.publicado) == ("Novamedical chile", "Santiago", "27 de Octubre de 2026")


def test_linkedin(monkeypatch):
    html = """<li><a class="base-card__full-link" href="https://cl.linkedin.com/jobs/view/tm-1?x=1"></a>
    <h3 class="base-search-card__title">TM Resonancia</h3><h4 class="base-search-card__subtitle">Clínica</h4>
    <span class="job-search-card__location">Talca</span><time datetime="2026-10-28"></time></li>"""
    monkeypatch.setattr(sitios, "obtener", lambda s, u, **k: R(html))
    av = sitios.linkedin(None, "x")[0]
    assert (av.titulo, av.url, av.publicado) == ("TM Resonancia", "https://cl.linkedin.com/jobs/view/tm-1", "2026-10-28")


def test_trabajando_json(monkeypatch):
    js = {"ofertas": [{"idOferta": 61, "nombreCargo": "TM Resonancia", "nombreEmpresa": "X", "nombreComuna": "Talca"}]}
    monkeypatch.setattr(sitios, "obtener", lambda s, u, **k: R(js=js))
    av = sitios.trabajando(None, "x")[0]
    assert av.url == "https://www.trabajando.cl/trabajo/61-tm-resonancia" and av.ubicacion == "Talca"


def test_laborum():
    class S:
        cookies = type("c", (), {"get_dict": lambda self, domain=None: {"x": 1}})()

        def post(self, *a, **k):
            return R(js={"content": [{"id": 9, "titulo": "TM RM", "empresa": "Y", "confidencial": False,
                                      "fechaPublicacion": "20-10-2026", "localizacion": "Talca", "tipoTrabajo": "Full-time"}]})

    av = sitios.laborum(S(), "x")[0]
    assert av.url == "https://www.laborum.cl/empleos/tm-rm-y-9.html"
    assert (av.publicado, av.jornada) == ("2026-10-20", "Jornada completa")


def test_jobspy(monkeypatch):
    import jobspy
    import pandas as pd

    monkeypatch.setattr(jobspy, "scrape_jobs", lambda **k: pd.DataFrame(
        [{"job_url": "https://g/1", "title": "TM", "company": float("nan"), "location": None, "date_posted": date(2026, 10, 28)}]))
    av = sitios.google(None, "x")[0]
    assert (av.sitio, av.empresa, av.publicado) == ("google", "", "2026-10-28")


def test_google_diagnostico(monkeypatch):
    import jobspy
    import pandas as pd

    df = pd.DataFrame()
    df.attrs = {"errors": {"google": "no job data returned"}}
    monkeypatch.setattr(jobspy, "scrape_jobs", lambda **k: df)

    class S:
        def get(self, url, **k):
            r = R("Our systems have detected unusual traffic from your computer network")
            r.url = "https://www.google.com/sorry/index"
            return r

    with pytest.raises(RuntimeError, match="bloqueó"):
        sitios.google(S(), "x")


def test_trabajando_sin_avisos_no_es_error(monkeypatch):
    def fake(s, u, **k):
        if "api/searchjob" in u:
            return R(js={"ofertas": []})
        if "sitemap" in u:
            return R("<urlset></urlset>")
        return R("<html></html>")

    monkeypatch.setattr(sitios, "obtener", fake)
    sitios._SITEMAP.clear()
    assert sitios.trabajando(None, "jefe imagenología") == []



# ------------------------------------------------------------------- marcas
def test_marcas(tmp_path):
    from buscador import marcas

    mk = {"avisos": {
        "a1": {"estado": "descartado", "titulo": "Tecnólogo Médico Scanner", "empresa": "Adecco"},
        "a2": {"estado": "postule", "cambio": "2026-10-20T12:00:00Z", "titulo": "TM RM", "empresa": "Clínica", "url": "u"},
        "a3": {"estado": "entrevista", "cambio": "2026-10-28T12:00:00Z", "titulo": "TM TC"},
    }, "empresas_descartadas": ["Manpower Chile"]}
    assert marcas.empresa_descartada("MANPOWER CHILE", mk)
    assert not marcas.empresa_descartada("Adecco", mk)
    assert m.firma({"titulo": "Tecnólogo/a Médico/a Scanner", "empresa": "ADECCO CHILE"}) in marcas.firmas_descartadas(mk, m.firma)
    ruta = tmp_path / "rec.json"
    acc = marcas.seguimiento(mk, ruta, "2026-10-29T12:00:00+00:00")
    assert [a["titulo"] for a in acc] == ["📌 Seguimiento: TM RM (Clínica)"]
    assert marcas.seguimiento(mk, ruta, "2026-10-30T12:00:00+00:00") == []  # una sola vez por etapa


# -------------------------------------------------------------- descripción
def test_descripcion_sube_a_prioritario(monkeypatch, cfg):
    from buscador import descripcion

    html = """<html><body><main><h1>Tecnólogo Médico</h1>
    <p>Centro de imágenes busca Tecnólogo Médico para su unidad de Resonancia Magnética 1.5T.
    Jornada completa, contrato indefinido. Renta $1.800.000 líquidos.</p></main></body></html>"""
    monkeypatch.setattr(descripcion, "obtener", lambda s, u, **k: R(html))
    monkeypatch.setattr(descripcion, "_permitido", lambda s, u: True)
    h = {"a": {"id": "a", "url": "https://x/1", "titulo": "Tecnólogo Médico", "afinidad": 2},
         "b": {"id": "b", "url": "https://x/2", "titulo": "Otro", "afinidad": 2, "descripcion": "ya leída"}}
    res = descripcion.enriquecer(None, h, ["a"], cfg["_prioritario_desc"], "2026-11-01T12:00:00+00:00")
    assert res["subieron_a_prioritario"] == 1 and h["a"]["afinidad"] == 3
    assert "Resonancia" in h["a"]["descripcion"]
    assert (h["a"]["renta"], h["a"]["jornada"], h["a"]["contrato"]) == ("$1.800.000", "Jornada completa", "Indefinido")
    assert h["b"]["descripcion"] == "ya leída"  # un aviso ya leído no se vuelve a bajar


def test_descripcion_respeta_robots(monkeypatch, cfg):
    from buscador import descripcion

    monkeypatch.setattr(descripcion, "_permitido", lambda s, u: False)
    h = {"a": {"id": "a", "url": "https://x/1", "titulo": "TM", "afinidad": 2}}
    res = descripcion.enriquecer(None, h, ["a"], cfg["_prioritario_desc"], "2026-11-01T12:00:00+00:00")
    assert res["sin_permiso"] == 1 and "robots" in h["a"]["descripcion_error"]


def test_descripcion_reintenta(monkeypatch, cfg):
    from buscador import descripcion

    def falla(s, u, **k):
        raise ConnectionError("caído")

    monkeypatch.setattr(descripcion, "obtener", falla)
    monkeypatch.setattr(descripcion, "_permitido", lambda s, u: True)
    h = {"a": {"id": "a", "url": "https://x/1", "titulo": "TM", "afinidad": 2}}
    for i in range(3):
        assert descripcion.enriquecer(None, h, [], cfg["_prioritario_desc"], "t")["errores"] == 1
    assert "no se pudo" in h["a"]["descripcion_error"]
    assert descripcion.enriquecer(None, h, [], cfg["_prioritario_desc"], "t")["errores"] == 0  # tras 3 fallas, se rinde


def test_chiletrabajos_rss(monkeypatch):
    xml = """<?xml version="1.0"?><rss><channel>
    <item><title>Tecnólogo/a Médico/a Resonancia | Talca</title><link>https://www.chiletrabajos.cl/trabajo/tm-rm-1</link>
      <description>Jornada completa, $1.500.000</description><pubDate>2026-10-31T12:00:00Z</pubDate></item>
    <item><title>Chofer | Santiago</title><link>https://www.chiletrabajos.cl/trabajo/chofer-2</link><pubDate>2026-10-31T12:00:00Z</pubDate></item>
    </channel></rss>"""

    class X(R):
        content = xml.encode()

    llamadas = []
    monkeypatch.setattr(sitios, "obtener", lambda s, u, **k: llamadas.append(u) or X(xml))
    sitios._RSS_CT.clear()
    monkeypatch.setattr(sitios, "RSS_CHILETRABAJOS", True)
    av = sitios.chiletrabajos(None, "tecnólogo médico resonancia")
    assert [a.titulo for a in av] == ["Tecnólogo/a Médico/a Resonancia"]
    assert (av[0].ubicacion, av[0].publicado, av[0].jornada) == ("Talca", "2026-10-31T12:00:00Z", "Jornada completa")
    assert sitios.chiletrabajos(None, "chofer")[0].titulo == "Chofer"
    assert len(llamadas) == 1  # el feed se descarga una sola vez por chequeo


def test_bne():
    class S:
        def post(self, url, json=None, **k):
            assert json["texto"] == "tecnólogo médico" and "size=50" in url
            return R(js={"content": [{"id": 1582003, "nombrePuesto": "Tecnólogo Médico Pabellón Hemodinamia",
                                       "empresario": {"nombreComercial": "REDSALUD CCHC", "logotipo": "x"},
                                       "region": {"nombre": "Metropolitana"}, "comuna": {"nombre": "Estación Central"},
                                       "rangoSalarial": {"nombre": "$1.660.001 - $1.810.000"},
                                       "jornadaLaboral": {"nombre": "Jornada Parcial/part time"},
                                       "fechaPublicacion": "2026-09-15", "descripcion": "Contrato indefinido"}]})

    av = sitios.bne(S(), "tecnólogo médico")[0]
    assert av.url == "https://www.bne.gob.cl/ofertas/1582003"
    assert (av.empresa, av.ubicacion) == ("REDSALUD CCHC", "Estación Central, Metropolitana")
    assert (av.renta, av.jornada, av.contrato, av.publicado) == ("$1.660.001 - $1.810.000", "Jornada Parcial/part time", "Indefinido", "2026-09-15")


# ------------------------------------------------------ LinkedIn por correo
CORREO = """Empleos de «Servicios médicos»
https://www.linkedin.com/comm/jobs/search-results/?keywords=Tecnologo+Medico&x=1

Customer Service Engineer
United Imaging Healthcare - Latin America
Región Metropolitana de Santiago
Solicitar con perfil y CV
Ver anuncio de empleo: https://www.linkedin.com/comm/jobs/view/4477202000/?trackingId=abc&otpToken=zzz

---------------------------------------------------------

Field Service Engineer I
Olympus Corporation
8550189
Ver anuncio de empleo: https://www.linkedin.com/comm/jobs/view/4453805613/?trackingId=def

---------------------------------------------------------

Ver todos los empleos: https://www.linkedin.com/comm/jobs/search-results/?keywords=x
"""


def test_correo_linkedin_parsear():
    from buscador import correo_linkedin as c

    av = c.parsear(CORREO, "2026-10-26T16:31:39+00:00")
    assert [(a["titulo"], a["empresa"], a["ubicacion"]) for a in av] == [
        ("Customer Service Engineer", "United Imaging Healthcare - Latin America", "Región Metropolitana de Santiago"),
        ("Field Service Engineer I", "Olympus Corporation", ""),
    ]
    assert av[0]["url"] == "https://www.linkedin.com/jobs/view/4477202000/"  # sin seguimiento ni tokens


def test_correo_linkedin_agregar(tmp_path, monkeypatch):
    from buscador import correo_linkedin as c

    monkeypatch.setattr(c, "IMPORTADOS", tmp_path / "imp.json")
    av = c.parsear(CORREO, "2026-10-26T16:31:39+00:00")
    assert c.agregar(av, "2026-10-27T00:00:00+00:00") == 2
    assert c.agregar(av, "2026-10-27T01:00:00+00:00") == 0  # sin duplicados
    assert c.agregar([], "2026-12-30T00:00:00+00:00") == 0 and c.cargar()["avisos"] == []  # retención 30 días


# ------------------------------------------------------------------ búsquedas extra y etiquetas (v1.23.0)
from buscador import extras, oportunidades  # noqa: E402


def _grupo(cfg, gid):
    return {g["id"]: g for g in extras.grupos(cfg)}[gid]


def test_grupo_otros_pide_rol_y_area(cfg):
    g = _grupo(cfg, "otros")
    assert extras.evaluar_grupo("Docente Tecnología Médica Imagenología", "Talca", "Universidad X", "", g, cfg) == 2
    assert extras.evaluar_grupo("Docente de Matemáticas", "Talca", "Colegio", "", g, cfg) == 0
    assert extras.evaluar_grupo("Coordinador de investigación clínica", "Santiago", "", "estudios con resonancia magnética", g, cfg) == 3
    assert extras.evaluar_grupo("Docente Tecnología Médica", "Antofagasta", "", "", g, cfg) == 0  # fuera de zona


def test_grupo_turnos_solo_maule(cfg):
    g = _grupo(cfg, "turnos")
    assert extras.evaluar_grupo("Reemplazo Tecnólogo Médico Imagenología", "Curicó, Maule", "", "", g, cfg) == 2
    assert extras.evaluar_grupo("Reemplazo Tecnólogo Médico Imagenología", "Concepción", "", "", g, cfg) == 0


def test_grupo_extranjero_sin_zona(cfg):
    g = _grupo(cfg, "extranjero")
    assert extras.evaluar_grupo("Técnico Superior en Imagen para el Diagnóstico - Resonancia", "Madrid", "", "", g, cfg) == 3
    assert extras.evaluar_grupo("Camarero", "Madrid", "", "", g, cfg) == 0


def test_perfil_en_ingles(cfg):
    assert m.evaluar("MRI Technologist", "Santiago", "", cfg) == 3
    assert m.evaluar("Clinical Specialist", "Santiago", "", cfg) == 2


@pytest.mark.parametrize("renta,esperado", [
    ("$610.001 - $760.000", [610001, 760000]),
    ("$ 1.141.173", [1141173]),
    ("$ 11.111.111", []),
    ("$9.504", []),
    ("$2.150.000 a $2.150.000", [2150000]),
    ("", []),
])
def test_montos(renta, esperado):
    assert extras.montos(renta) == esperado


def test_etiquetas():
    d = {"titulo": "Tecnólogo Médico Resonancia (reemplazo)", "ubicacion": "Rancagua, Región VI", "jornada": "Turno 4x3", "renta": "$1.200.000"}
    extras.etiquetar(d)
    assert d["region"] == "O'Higgins"
    assert d["categoria"] == "resonancia"
    assert "reemplazo" in d["jornada_tipo"] and "turnos" in d["jornada_tipo"]
    assert d["renta_monto"] == [1200000]
    assert extras.region("Santiago - Las condes, R.Metropolitana") == "Metropolitana"
    assert extras.region("4,2", "TM para Temuco") == "Araucanía"
    assert extras.categoria("Jefe de Imagenología") == "jefatura"


def test_republicados(tmp_path):
    ruta = tmp_path / "claves.json"
    viejo = {"id": "a1", "sitio": "computrabajo", "titulo": "TM Resonancia", "empresa": "Clínica X", "encontrado": "2026-12-01T10:00:00+00:00"}
    extras.marcar_republicados({"a1": viejo}, set(), ruta, "2026-12-01T10:00:00+00:00")
    nuevo = {"id": "b2", "sitio": "computrabajo", "titulo": "TM Resonancia", "empresa": "Clínica X S.A.", "encontrado": "2026-12-10T10:00:00+00:00"}
    hist = {"a1": viejo, "b2": nuevo}
    assert extras.marcar_republicados(hist, {"b2"}, ruta, "2026-12-10T10:00:00+00:00") == 1
    assert nuevo["republicado"] == {"veces": 2, "primero": "2026-12-01"}
    # En el chequeo siguiente se conserva la marca, sin volver a contarla.
    nuevo.pop("republicado")
    assert extras.marcar_republicados(hist, set(), ruta, "2026-12-10T12:00:00+00:00") == 0
    assert nuevo["republicado"]["veces"] == 2 and "republicado" not in viejo


def test_rentas_acumuladas(tmp_path):
    ruta = tmp_path / "rentas.json"
    d = {"id": "x", "titulo": "TM", "renta": "$900.000", "encontrado": "2026-12-01T10:00:00+00:00"}
    extras.etiquetar(d)
    datos = extras.acumular_rentas({"x": d}, ruta, "2026-12-01T10:00:00+00:00")
    assert datos["avisos"]["x"]["monto"] == [900000]
    # Si el aviso desaparece del historial, la renta se conserva.
    assert extras.acumular_rentas({}, ruta, "2026-12-20T10:00:00+00:00")["avisos"]["x"]["monto"] == [900000]


def test_licitaciones_filtra(monkeypatch):
    js = {"Listado": [
        {"CodigoExterno": "1-1-LE26", "Nombre": "Servicio de resonancia magnética para el Hospital", "FechaCierre": "2027-01-10T15:00:00"},
        {"CodigoExterno": "2-2-LP26", "Nombre": "Compra de alimentos", "FechaCierre": "2027-01-05T15:00:00"},
        {"CodigoExterno": "3-3-LE26", "Nombre": "Informes de imagenología por telerradiología", "FechaCierre": "2027-01-03T15:00:00"},
    ]}
    monkeypatch.setattr(oportunidades, "obtener", lambda s, url: R(js=js))
    lic, err = oportunidades.licitaciones(None, "TICKET")
    assert not err and [x["codigo"] for x in lic] == ["1-1-LE26", "3-3-LE26"]
    assert lic[0]["resonancia"] and "idlicitacion=1-1-LE26" in lic[0]["url"]
    assert oportunidades.licitaciones(None, None) == ([], "sin_ticket")


def test_vigilancia_solo_cargos(monkeypatch, tmp_path):
    ruta = tmp_path / "vig.json"
    pg = [{"nombre": "Clínica", "url": "https://ejemplo.cl/empleo", "solo_cargos": True}]
    monkeypatch.setattr(vigilancia, "_permitido", lambda s, u, c: True)
    html = {"v": "<body><p>Bienvenidos</p></body>"}
    monkeypatch.setattr(vigilancia, "obtener", lambda s, u: R(text=html["v"]))
    vigilancia.revisar(None, pg, ruta, "t1")
    html["v"] = "<body><p>Bienvenidos</p><p>Noticia del aniversario</p></body>"
    assert vigilancia.revisar(None, pg, ruta, "t2")[1] == []
    html["v"] = html["v"].replace("</body>", "<p>Concurso Tecnólogo Médico Imagenología</p></body>")
    assert len(vigilancia.revisar(None, pg, ruta, "t3")[1]) == 1


def test_paginas_a_vigilar_incluye_marcas(cfg):
    mk = {"avisos": {}, "empresas_descartadas": [], "centros": {"Clínica Lircay (Achs Salud)": {"empleo": "https://ejemplo.cl/trabaja"}, "Otra": {"empleo": "no-es-url"}}}
    pags = m.paginas_a_vigilar(cfg, m.cargar_directorio(), mk)
    assert [p["url"] for p in pags if p.get("solo_cargos")] == ["https://ejemplo.cl/trabaja"]


def test_directorio_valido():
    d = m.cargar_directorio()
    assert len(d["centros"]) > 30 and d["industria"] and d["eventos"]
    for c in d["centros"] + d["industria"]:
        assert c.get("nombre") and c.get("tipo")
        assert not c.get("web") or c["web"].startswith("https://")


def test_radar_gdelt(monkeypatch, cfg):
    js = {"articles": [
        {"title": "Hospital de Linares inaugura nuevo resonador magnético", "url": "https://diario.cl/a", "domain": "diario.cl", "seendate": "20261215T120000Z"},
        {"title": "Resonancia magnética: qué es y cómo prepararse", "url": "https://diario.cl/b", "domain": "diario.cl", "seendate": "20261216T120000Z"},
        {"title": "Clínica de Antofagasta incorpora resonador de 3 teslas", "url": "https://diario.cl/c", "domain": "otro.cl", "seendate": "20261218T120000Z"},
    ]}
    vistos = []
    monkeypatch.setattr(oportunidades, "_permitido", lambda s, u: True)
    class S:
        def get(self, u, timeout=0):
            vistos.append(u)
            return R(js=js)
    rad, err = oportunidades.radar(S(), [], cfg["_zona_si"])
    assert not err and [r["url"] for r in rad] == ["https://diario.cl/a", "https://diario.cl/c"]
    assert rad[0]["en_zona"] and rad[0]["fecha"] == "2026-12-15" and not rad[1]["en_zona"]
    assert "sourcecountry%3ACI" in vistos[0] and len(vistos) == 1


def test_radar_429(monkeypatch, cfg):
    monkeypatch.setattr(oportunidades, "_permitido", lambda s, u: True)
    class S:
        def get(self, u, timeout=0):
            return R(status=429)
    rad, err = oportunidades.radar(S(), [], cfg["_zona_si"])
    assert rad == [] and err.startswith("GDELT")


# ------------------------------------------------------------------ descripciones basura (v1.23.2)
@pytest.mark.parametrize("texto,basura", [
    ("You need to enable JavaScript to run this app.\n.\n.\n.", True),
    ("Iniciar sesión\nCrear cuenta\nInicio\n/\nOfertas", True),
    ("", True),
    ("Clínica busca Tecnólogo Médico con mención en imagenología para el servicio de resonancia magnética, "
     "jornada completa, turnos rotativos, experiencia mínima de dos años en equipos de 1.5T.", False),
])
def test_es_basura(texto, basura):
    from buscador import descripcion
    assert descripcion.es_basura(texto) is basura


def test_limpiar_basura():
    from buscador import descripcion
    h = {"a": {"descripcion": "You need to enable JavaScript to run this app."}, "b": {"descripcion": "x " * 5 + "Tecnólogo médico para resonancia magnética con experiencia en equipos Siemens y Philips, turnos y jornada completa en Talca"}}
    assert descripcion.limpiar_basura(h) == 1
    assert "descripcion" not in h["a"] and "JavaScript" in h["a"]["descripcion_error"] and h["b"]["descripcion"]


def test_texto_de_html():
    from buscador.comun import texto_de_html
    assert texto_de_html("<p>Hola&nbsp;mundo</p><ul><li>Uno</li><li>Dos</li></ul>") == "Hola mundo\nUno\nDos"


# ------------------------------------------------------------------ v1.24.0
def test_empresas_nuevas(tmp_path):
    ruta = tmp_path / "empresas.json"
    a = {"id": "a", "empresa": "Clínica Uno S.A.", "sitio": "laborum", "encontrado": "2026-12-01T10:00:00+00:00"}
    extras.acumular_empresas({"a": a}, ruta, "2026-12-01T10:00:00+00:00")
    assert "empresa_nueva" not in a  # primera corrida: base
    b = {"id": "b", "empresa": "Centro Dos", "sitio": "bne", "encontrado": "2026-12-05T10:00:00+00:00"}
    c = {"id": "c", "empresa": "CLINICA UNO", "sitio": "bne", "encontrado": "2026-12-05T10:00:00+00:00"}
    d = extras.acumular_empresas({"a": a, "b": b, "c": c}, ruta, "2026-12-05T10:00:00+00:00")
    assert b["empresa_nueva"] == "2026-12-05" and "empresa_nueva" not in c
    assert sorted(d["empresas"]["clinica uno"]["avisos"]) == ["a", "c"]
    extras.acumular_empresas({"b": b}, ruta, "2026-12-30T10:00:00+00:00")
    assert "empresa_nueva" not in b  # pasaron más de 14 días
    assert extras.clave_empresa("Empresa confidencial") == ""
    assert extras.clave_empresa("Importante empresa de la salud") == ""
    d = {"titulo": "TM", "empresa": "Rotter &amp; krauss"}
    extras.etiquetar(d)
    assert d["empresa"] == "Rotter & krauss"


def test_robots_vigilados(tmp_path, monkeypatch):
    from buscador import robots_vigilados as rv
    ruta = tmp_path / "robots.json"
    txt = {"v": "User-agent: *\nAllow: /\n"}
    class S:
        def get(self, u, timeout=0):
            return R(text=txt["v"])
    assert rv.revisar(S(), ["computrabajo", "desconocido"], ruta, "2026-12-01T10:00:00+00:00") == []
    txt["v"] = "User-agent: *\nDisallow: /ofertas-de-trabajo/\n"
    assert rv.revisar(S(), ["computrabajo"], ruta, "2026-12-01T12:00:00+00:00") == []  # aún no pasan 24 h
    acc = rv.revisar(S(), ["computrabajo"], ruta, "2026-12-02T12:00:00+00:00")
    assert acc[0]["accion"] == "abrir" and "Computrabajo" in acc[0]["titulo"]
    txt["v"] = "User-agent: *\nAllow: /\n"
    acc = rv.revisar(S(), ["computrabajo"], ruta, "2026-12-03T12:00:00+00:00")
    assert acc[0]["accion"] == "cerrar"


def test_configuracion_publica(cfg):
    c = m.configuracion_publica(cfg)
    assert c["palabras_clave"] and "ubicaciones" in c and not any(k.startswith("_") for k in c)
    assert {g["nombre"] for g in c["busquedas_extra"]} >= {"Otros caminos", "Extranjero"}
