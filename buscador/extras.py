"""Búsquedas extra, etiquetas de cada aviso, rentas observadas y avisos republicados.

- Búsquedas extra (config.yml → busquedas_extra): grupos con palabras clave y perfil
  propios (docencia, operación remota, turnos, extranjero, industria…). Sus avisos se
  guardan con el campo "grupo" y la página los muestra en pestañas aparte, sin mezclarlos
  con la cola principal. Cada grupo corre cada cierto número de horas (cada_horas).
- Etiquetas: región, tipo de jornada (completa, part time, turnos, reemplazo,
  honorarios…), categoría del cargo y renta en pesos, para filtrar en la página.
- Rentas observadas: se acumulan en rentas.json (no se borran con el aviso), como
  referencia de cuánto se ofrece por región y tipo de cargo.
- Republicados: claves.json recuerda cada cargo + empresa visto; si un aviso nuevo
  repite uno anterior con otro enlace, se marca como republicado.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .comun import normalizar


# ----------------------------------------------------------------------------- patrones
def _patron(termino: str) -> re.Pattern | None:
    t = normalizar(str(termino))
    if not t:
        return None
    prefijo = t.endswith("*")
    t = re.escape(t.rstrip("*").strip())
    return re.compile(rf"\b{t}" + ("" if prefijo else r"\b"))


def _patrones(lista) -> list[re.Pattern]:
    return [p for p in map(_patron, lista or []) if p]


def _alguno(pats, texto: str) -> bool:
    return any(p.search(texto) for p in pats)


# ----------------------------------------------------------------------------- grupos
def grupos(cfg: dict) -> list[dict]:
    """Grupos de búsqueda extra, con sus patrones ya compilados."""
    out = []
    for g in cfg.get("busquedas_extra") or []:
        if not g.get("id") or g.get("activo") is False:
            continue
        g = dict(g)
        g.setdefault("nombre", g["id"])
        g.setdefault("palabras", [])
        g.setdefault("sitios", ["computrabajo", "chiletrabajos", "trabajando", "laborum", "bne"])
        g.setdefault("cada_horas", 6)
        g["_rol"] = _patrones(g.get("rol"))
        g["_area"] = _patrones(g.get("area"))
        g["_zona"] = _patrones(g.get("ubicaciones"))
        out.append(g)
    return out


def toca(g: dict, ultimo: str | None, t: str) -> bool:
    if not ultimo:
        return True
    try:
        dif = (datetime.fromisoformat(t) - datetime.fromisoformat(ultimo)).total_seconds()
    except ValueError:
        return True
    return dif >= float(g["cada_horas"]) * 3600 - 600


def evaluar_grupo(titulo: str, ubicacion: str, empresa: str, descripcion: str, g: dict, cfg: dict) -> int:
    """0 = no corresponde al grupo; 2 = sí; 3 = sí y menciona resonancia."""
    tit = normalizar(titulo)
    tit = re.sub(r"\((?:a|as|o|os|es)\)|/(?:a|as|o|os|es)\b", "", tit)
    if _alguno(cfg["_excluir"], tit):
        return 0
    texto = f"{tit} {normalizar(empresa)}"
    if g["_rol"] and not _alguno(g["_rol"], texto):
        return 0
    if g["_area"] and not (_alguno(g["_area"], texto) or _alguno(g["_area"], normalizar(descripcion))):
        return 0
    zona = g.get("zona", True)
    ub = normalizar(ubicacion)
    if zona == "lista":  # solo las ubicaciones del grupo (por ejemplo, el Maule)
        if not (_alguno(g["_zona"], ub) or _alguno(g["_zona"], tit)):
            return 0
    elif zona:  # la misma zona de la búsqueda principal
        if cfg["_zona_si"] and not (ub and _alguno(cfg["_zona_si"], ub)):
            if _alguno(cfg["_zona_no"], ub) or _alguno(cfg["_zona_no"], tit):
                return 0
    return 3 if _alguno(cfg["_prioritario_desc"], tit) or _alguno(cfg["_prioritario_desc"], normalizar(descripcion)) else 2


# ----------------------------------------------------------------------------- etiquetas
REGIONES = [
    ("Metropolitana", r"metropolitan|santiago|providencia|las condes|vitacura|nunoa|maipu|puente alto|la florida|recoleta|independencia|quilicura|estacion central|penalolen|san miguel|la reina|lo barnechea|huechuraba|pudahuel|macul|\brm\b"),
    ("O'Higgins", r"higgins|libertador|rancagua|san fernando|santa cruz|rengo|region vi\b"),
    ("Maule", r"maule|talca|curico|linares|cauquenes|constitucion|molina|parral|san javier|region vii\b"),
    ("Ñuble", r"nuble|chillan|san carlos|region xvi\b"),
    ("Biobío", r"bio ?bio|concepcion|talcahuano|los angeles|coronel|chiguayante|san pedro de la paz|hualpen|lota|region viii\b"),
    ("Araucanía", r"araucania|temuco|angol|villarrica|pucon|padre las casas|region ix\b"),
    ("Los Ríos", r"los rios|valdivia|la union|panguipulli|region xiv\b"),
    ("Los Lagos", r"los lagos|puerto montt|osorno|puerto varas|castro|chiloe|region x\b"),
    ("Valparaíso", r"valparaiso|vina del mar|quilpue|quillota|los andes|san antonio|villa alemana|region v\b"),
    ("Norte", r"arica|iquique|tarapaca|antofagasta|calama|atacama|copiapo|coquimbo|la serena|ovalle|vallenar"),
    ("Austral", r"aysen|aisen|coyhaique|magallanes|punta arenas"),
    ("Extranjero", r"espana|madrid|barcelona|valencia|sevilla|peru|lima|argentina|colombia|mexico|remote|remoto"),
]
_REG = [(n, re.compile(p)) for n, p in REGIONES]

JORNADAS = [
    ("reemplazo", r"reemplaz|suplenc|interin"),
    ("turnos", r"turno|4x3|7x7|4x4|cuarto turno|4to turno|sistema de turno|noche|nocturn"),
    ("part_time", r"part ?time|parcial|media jornada|medio tiempo|\d{1,2} ?(?:hrs|horas) semanales"),
    ("honorarios", r"honorario|boleta"),
    ("fin_de_semana", r"fin(?:es)? de semana|sabado|domingo"),
    ("completa", r"jornada completa|full ?time|tiempo completo|44 ?(?:hrs|horas)|42 ?(?:hrs|horas)|40 ?(?:hrs|horas)"),
    ("indefinido", r"indefinid"),
    ("plazo_fijo", r"plazo fijo"),
]
_JOR = [(n, re.compile(p)) for n, p in JORNADAS]

CATEGORIAS = [
    ("jefatura", r"\bjef|coordinad|supervis|encargad|director|gerente|subjef"),
    ("industria", r"aplicacion|application|clinical specialist|especialista clinic|product specialist|especialista de producto|ventas|account|comercial"),
    ("docencia", r"docen|academic|profesor|instructor|relator|capacitad"),
    ("investigacion", r"investigaci|ensayo|estudio clinic|research"),
    ("resonancia", r"resonanci|resonador|\brmn\b|\bmri\b|\bmr\b"),
    ("scanner", r"scanner|escaner|tomograf|\btc\b|\btac\b|\bct\b"),
    ("radiologia", r"radiolog|rayos|radiograf|mamograf|densitometr|ecograf"),
    ("imagenologia", r"imagen"),
]
_CAT = [(n, re.compile(p)) for n, p in CATEGORIAS]


def region(ubicacion: str, titulo: str = "") -> str:
    ub = normalizar(ubicacion)
    for n, p in _REG:
        if p.search(ub):
            return n
    tit = normalizar(titulo)
    for n, p in _REG:
        if n != "Metropolitana" and p.search(tit):
            return n
    return ""


def tipos_jornada(d: dict) -> list[str]:
    texto = normalizar(" ".join(str(d.get(k) or "") for k in ("jornada", "contrato", "titulo")))
    desc = normalizar((d.get("descripcion") or "")[:1500])
    out = [n for n, p in _JOR if p.search(texto)]
    # En la descripción solo se buscan los tipos claros, para no llenar de etiquetas.
    for n, p in _JOR:
        if n not in out and n in ("reemplazo", "turnos", "part_time", "honorarios") and p.search(desc):
            out.append(n)
    return out


def categoria(titulo: str) -> str:
    t = normalizar(titulo)
    for n, p in _CAT:
        if p.search(t):
            return n
    return "otros"


def montos(renta: str) -> list[int]:
    """'$610.001 - $760.000' → [610001, 760000]. Solo montos con forma de sueldo mensual
    (entre $300.000 y $6.000.000); descarta valores de relleno como $11.111.111."""
    out = []
    for m in re.findall(r"\$?\s?(\d{1,3}(?:[.,]\d{3})+|\d{6,8})", renta or ""):
        n = int(re.sub(r"[.,]", "", m))
        if not (300_000 <= n <= 6_000_000):
            continue
        if len(set(str(n))) == 1:  # 1.111.111, 2.222.222…
            continue
        out.append(n)
    return sorted(set(out))[:2]


def etiquetar(d: dict) -> None:
    for k in ("titulo", "empresa", "ubicacion"):  # algunos sitios entregan "&amp;" en vez de "&"
        if d.get(k) and "&" in d[k]:
            d[k] = __import__("html").unescape(d[k])
    d["region"] = region(d.get("ubicacion", ""), d.get("titulo", ""))
    d["jornada_tipo"] = tipos_jornada(d)
    d["categoria"] = categoria(d.get("titulo", ""))
    m = montos(d.get("renta") or "")
    if m:
        d["renta_monto"] = m
    else:
        d.pop("renta_monto", None)


# ----------------------------------------------------------------------------- rentas
def acumular_rentas(historial: dict[str, dict], ruta: Path, t: str) -> dict:
    """Guarda en rentas.json la renta de cada aviso que la informa (no se borra con el
    aviso). Devuelve el contenido, para que la página lo use."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {"desde": t, "avisos": {}}
    reg = datos.setdefault("avisos", {})
    for d in historial.values():
        if d.get("duplicado_de") or not d.get("renta_monto"):
            continue
        reg[d["id"]] = {
            "fecha": (d.get("encontrado") or t)[:10],
            "monto": d["renta_monto"],
            "region": d.get("region", ""),
            "categoria": d.get("categoria", ""),
            "jornada": d.get("jornada_tipo", []),
            "titulo": d.get("titulo", ""),
            "empresa": d.get("empresa", ""),
            "grupo": d.get("grupo", ""),
        }
    datos["hasta"] = t
    ruta.write_text(json.dumps(datos, ensure_ascii=False) + "\n", encoding="utf-8")
    return datos


# ----------------------------------------------------------------------------- republicados
def clave_aviso(d: dict) -> str | None:
    """Cargo + empresa (o + sitio si la empresa no se informa), normalizados."""
    tit = normalizar(d.get("titulo"))
    tit = re.sub(r"\((?:a|as|o|os)\)|/(?:a|as|o|os)\b", "", tit)
    tit = re.sub(r"[^a-z0-9 ]", " ", tit)
    tit = re.sub(r"\s+", " ", tit).strip()
    if not tit:
        return None
    emp = normalizar(d.get("empresa"))
    emp = re.sub(r"\b(s\.?a\.?|spa|ltda|limitada|chile)\b|[^a-z0-9 ]", " ", emp)
    emp = re.sub(r"\s+", " ", emp).strip()
    if emp in ("", "confidencial", "empresa confidencial", "importante empresa", "reservado"):
        emp = "@" + (d.get("sitio") or "")
    return f"{tit}|{emp}"


def marcar_republicados(historial: dict[str, dict], nuevos_ids: set[str], ruta: Path, t: str,
                        dias_minimos: int = 3) -> int:
    """Registra cada cargo + empresa visto. Un aviso nuevo cuya clave ya se había visto
    con otro enlace hace al menos dias_minimos días se marca "republicado"."""
    try:
        claves = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        claves = {}
    primera_vez = not claves
    marcados = 0
    ahora = datetime.fromisoformat(t)
    for d in sorted(historial.values(), key=lambda x: x.get("encontrado", "")):
        k = clave_aviso(d)
        if not k:
            continue
        c = claves.get(k)
        if c is None:
            claves[k] = {"primero": (d.get("encontrado") or t)[:10], "ids": [d["id"]], "veces": 1}
            continue
        if d["id"] in c["ids"]:
            veces = (c.get("rep") or {}).get(d["id"])
            if veces:
                d["republicado"] = {"veces": veces, "primero": c["primero"]}
            else:
                d.pop("republicado", None)
            continue
        try:
            dias = (ahora - datetime.fromisoformat(c["primero"] + "T12:00:00+00:00")).days
        except ValueError:
            dias = 99
        c["ids"] = (c["ids"] + [d["id"]])[-10:]
        if d["id"] in nuevos_ids and not primera_vez and dias >= dias_minimos:
            c["veces"] = c.get("veces", 1) + 1
            c.setdefault("rep", {})[d["id"]] = c["veces"]
            d["republicado"] = {"veces": c["veces"], "primero": c["primero"]}
            marcados += 1
    ruta.write_text(json.dumps(claves, ensure_ascii=False) + "\n", encoding="utf-8")
    return marcados


# ----------------------------------------------------------------------------- empresas
def clave_empresa(nombre: str) -> str:
    e = normalizar(nombre)
    e = re.sub(r"\b(s\.?a\.?|spa|ltda|limitada|chile|e\.?i\.?r\.?l\.?)\b|[^a-z0-9 ]", " ", e)
    e = re.sub(r"\s+", " ", e).strip()
    if e in ("", "confidencial", "empresa confidencial", "reservado", "empresa") or e.startswith(
            ("importante empresa", "empresa confidencial", "prestigiosa", "reconocida empresa", "empresa del rubro")):
        return ""
    return e


def acumular_empresas(historial: dict[str, dict], ruta: Path, t: str, dias_nueva: int = 14) -> dict:
    """Registro permanente de empresas (empresas.json): cuándo se vio cada una por primera
    vez y qué avisos publicó. Marca en el aviso "empresa_nueva" (fecha) si la empresa
    apareció por primera vez hace menos de dias_nueva días. En la primera corrida todas
    las empresas quedan como base (no se marcan como nuevas)."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    base = not datos
    emp = datos.setdefault("empresas", {})
    datos.setdefault("desde", t)
    hoy = t[:10]
    for d in sorted(historial.values(), key=lambda x: x.get("encontrado", "")):
        if d.get("duplicado_de"):
            continue
        k = clave_empresa(d.get("empresa", ""))
        if not k:
            continue
        e = emp.get(k)
        fecha = (d.get("encontrado") or t)[:10]
        if e is None:
            e = emp[k] = {"nombre": d["empresa"], "primero": fecha, "avisos": {}, "sitios": [], "base": base}
        e["avisos"][d["id"]] = e["avisos"].get(d["id"]) or fecha
        if len(e["avisos"]) > 300:
            e["avisos"] = dict(sorted(e["avisos"].items(), key=lambda x: x[1])[-300:])
        if d.get("sitio") and d["sitio"] not in e["sitios"]:
            e["sitios"].append(d["sitio"])
        e["ultimo"] = max(e.get("ultimo", ""), fecha)
        try:
            dias = (datetime.fromisoformat(hoy) - datetime.fromisoformat(e["primero"])).days
        except ValueError:
            dias = 99
        if not e.get("base") and dias <= dias_nueva:
            d["empresa_nueva"] = e["primero"]
        else:
            d.pop("empresa_nueva", None)
    datos["hasta"] = t
    ruta.write_text(json.dumps(datos, ensure_ascii=False) + "\n", encoding="utf-8")
    return datos
