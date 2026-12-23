"""Oportunidades antes del aviso: licitaciones de imagenología y radar de resonadores.

- Licitaciones (Mercado Público): servicios de resonancia o imagenología, compras de
  equipos y asesorías, que suelen traer contrataciones. Usa la API oficial de
  ChileCompra, que pide un "ticket" gratuito: se guarda como secreto del repositorio
  (MERCADOPUBLICO_TICKET). Sin ticket, la página explica cómo obtenerlo.
- Radar de resonadores: noticias recientes de medios chilenos sobre centros que
  instalan o inauguran un resonador, para postular antes de que salga el aviso. Usa la
  API pública de GDELT (índice abierto de noticias, sin clave; pide no más de una
  consulta cada 5 segundos). Google Noticias no se usa: su robots.txt no lo permite.

Ambas se revisan cada cierto número de horas y guardan su resultado en
docs/data/oportunidades.json.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus, urlsplit
from urllib.robotparser import RobotFileParser

from .comun import USER_AGENT, limpio, normalizar, obtener

API_MP = "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"
FICHA_MP = "https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion={}"
GDELT = ("https://api.gdeltproject.org/api/v2/doc/doc?query={}&mode=ArtList&format=json"
         "&maxrecords=150&timespan={}d&sort=DateDesc")

LICITACION_SI = re.compile(
    r"resonanci|resonador|imagenolog|radiolog|tomograf|scanner|escaner|rayos x|mamograf|"
    r"tecnolog[oa]s? medic|informe[s]? de imagen|telerradiolog|teleradiolog|pacs\b"
)
LICITACION_RM = re.compile(r"resonanci|resonador")
RADAR_SI = re.compile(r"resonador|resonancia magnetica|resonancia nuclear")
RADAR_ACCION = re.compile(r"nuev|instal|inaugur|adquir|llega|incorpor|compra|implement|estren|recib|licita|abre|apertura|amplia|"
                          r"habilit|marcha|funcionamiento|inicia|entreg|moderniz|primer|suma|dispone|cuenta con|operativ")


def _permitido(s, url: str) -> bool:
    p = urlsplit(url)
    rp = RobotFileParser()
    try:
        r = s.get(f"{p.scheme}://{p.netloc}/robots.txt", timeout=15)
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
    except Exception:
        rp.parse([])
    return rp.can_fetch(USER_AGENT, url)


def licitaciones(s, ticket: str | None) -> tuple[list[dict], str]:
    """Licitaciones activas cuyo nombre calza con imagenología. Devuelve (lista, error)."""
    if not ticket:
        return [], "sin_ticket"
    r = obtener(s, f"{API_MP}?estado=activas&ticket={ticket}")
    datos = r.json()
    out = []
    for x in datos.get("Listado") or []:
        nombre = limpio(x.get("Nombre") or "")
        n = normalizar(nombre)
        if not LICITACION_SI.search(n):
            continue
        codigo = x.get("CodigoExterno") or ""
        out.append({
            "codigo": codigo,
            "nombre": nombre,
            "cierre": (x.get("FechaCierre") or "")[:10],
            "url": FICHA_MP.format(codigo),
            "resonancia": bool(LICITACION_RM.search(n)),
        })
    out.sort(key=lambda x: (not x["resonancia"], x["cierre"] or "9999"))
    return out, ""


ULTIMO_RADAR: dict = {}  # cuántos titulares trajo GDELT y una muestra, para el diagnóstico


def radar(s, consultas: list[str], zona_si, dias: int = 45) -> tuple[list[dict], str]:
    """Noticias recientes de medios chilenos sobre resonadores nuevos. Devuelve (lista, error).
    "consultas" son términos extra para la búsqueda (además de resonador / resonancia).
    Se prueban variantes del filtro de país hasta que GDELT devuelva titulares."""
    terminos = ["resonador", '"resonancia magnetica"'] + [c for c in (consultas or []) if c and len(c) < 60]
    base = "(" + " OR ".join(dict.fromkeys(terminos)) + ")"
    variantes = [f"{base} sourcecountry:CI", f"{base} sourcecountry:chile", f"{base} sourcelang:spanish"]
    arts, intentos = [], []
    for i, q in enumerate(variantes):
        url = GDELT.format(quote_plus(q), dias)
        if i == 0 and not _permitido(s, url):
            return [], "el robots.txt de GDELT no permite consultar su API automáticamente"
        if i:
            time.sleep(6)  # GDELT pide no más de una consulta cada 5 segundos
        r = obtener(s, url)
        try:
            arts = r.json().get("articles") or []
        except ValueError:
            arts = []
        if q.endswith("sourcelang:spanish"):  # sin filtro de país: solo medios .cl
            arts = [x for x in arts if (x.get("domain") or "").endswith(".cl") or x.get("sourcecountry") == "Chile"]
        intentos.append({"consulta": q[-24:], "titulares": len(arts), "respuesta": r.text[:160] if not arts else ""})
        if arts:
            break
    ULTIMO_RADAR.clear()
    ULTIMO_RADAR.update({"titulares": len(arts), "muestra": [limpio(x.get("title") or "")[:120] for x in arts[:8]], "intentos": intentos})
    out, vistos = [], set()
    for x in arts:
        titulo = limpio(x.get("title") or "")
        n = normalizar(titulo)
        if not titulo or n in vistos or not (RADAR_SI.search(n) and RADAR_ACCION.search(n)):
            continue
        vistos.add(n)
        f = x.get("seendate") or ""
        fecha = f"{f[:4]}-{f[4:6]}-{f[6:8]}" if re.match(r"\d{8}", f) else ""
        out.append({
            "titulo": titulo,
            "url": x.get("url") or "",
            "fuente": x.get("domain") or "",
            "fecha": fecha,
            "en_zona": any(p.search(n) for p in zona_si),
        })
    out.sort(key=lambda x: x["fecha"], reverse=True)
    out.sort(key=lambda x: not x["en_zona"])
    return out[:40], ""


def revisar(s, cfg: dict, ruta: Path, t: str) -> dict:
    """Revisa licitaciones y radar si toca (cada N horas) y guarda el resultado."""
    try:
        previo = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previo = {}
    op = cfg.get("oportunidades") or {}
    cada = float(op.get("cada_horas", 6) or 6)
    ult = previo.get("revisado")
    if ult:
        try:
            if (datetime.fromisoformat(t) - datetime.fromisoformat(ult)).total_seconds() < cada * 3600 - 600:
                return previo
        except ValueError:
            pass
    res = dict(previo)
    res["revisado"] = t
    if op.get("licitaciones", True):
        try:
            lic, err = licitaciones(s, os.environ.get("MERCADOPUBLICO_TICKET", "").strip() or None)
            res["licitaciones"], res["licitaciones_error"] = lic, err
        except Exception as e:
            res["licitaciones_error"] = f"{type(e).__name__}: {str(e)[:160]}"
    if op.get("radar", True):
        consultas = op.get("radar_consultas") or []
        try:
            rad, err = radar(s, consultas, cfg["_zona_si"])
            res["radar"], res["radar_error"] = rad, err
            res["radar_revisados"] = ULTIMO_RADAR.get("titulares", 0)
            res["radar_muestra"] = ULTIMO_RADAR.get("muestra", [])
            res["radar_intentos"] = ULTIMO_RADAR.get("intentos", [])
        except Exception as e:
            res["radar_error"] = f"{type(e).__name__}: {str(e)[:160]}"
    ruta.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return res
