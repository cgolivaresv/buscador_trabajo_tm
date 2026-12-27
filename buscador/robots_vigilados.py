"""Robots vigilados: revisa una vez al día el robots.txt de cada sitio que se consulta.

Si un sitio cambia su robots.txt y deja de permitir alguna de las direcciones que usa
el buscador, abre un issue (y lo cierra si vuelve a permitirlas). Así el buscador
sigue respetando las reglas de cada sitio aunque cambien.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.robotparser import RobotFileParser

from .comun import USER_AGENT

# Direcciones representativas de lo que lee cada fuente (búsqueda, servicio y ficha).
URLS = {
    "computrabajo": ["https://cl.computrabajo.com/ofertas-de-trabajo/?q=tecnologo+medico",
                     "https://cl.computrabajo.com/ofertas-de-trabajo/oferta-de-trabajo-de-tecnologo-medico-123"],
    "chiletrabajos": ["https://www.chiletrabajos.cl/encuentra-un-empleo?2=tecnologo&action=search",
                      "https://www.chiletrabajos.cl/rss.xml", "https://www.chiletrabajos.cl/trabajo/tecnologo-medico-123"],
    "trabajando": ["https://www.trabajando.cl/api/searchjob?palabraClave=tecnologo",
                   "https://www.trabajando.cl/trabajo-empleo/tecnologo"],
    "laborum": ["https://www.laborum.cl/empleos-busqueda-tecnologo.html", "https://www.laborum.cl/api/avisos/searchV2"],
    "bne": ["https://www.bne.gob.cl/api/ofertas/busqueda", "https://www.bne.gob.cl/ofertas/123"],
    "indeed": ["https://cl.indeed.com/jobs?q=tecnologo+medico"],
    "indeed_es": ["https://es.indeed.com/jobs?q=tecnico+resonancia"],
}
NOMBRES = {"computrabajo": "Computrabajo", "chiletrabajos": "Chiletrabajos", "trabajando": "Trabajando.cl",
           "laborum": "Laborum", "bne": "Bolsa Nacional de Empleo", "indeed": "Indeed", "indeed_es": "Indeed España"}
CADA_HORAS = 24


def titulo_issue(sitio: str) -> str:
    return f"Robots: {NOMBRES.get(sitio, sitio)} ya no permite leer algunas páginas"


def revisar(s, sitios: list[str], ruta: Path, t: str) -> list[dict]:
    """Devuelve acciones de issue (abrir/cerrar) y guarda el estado en robots.json."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    acciones = []
    for sitio in sitios:
        urls = URLS.get(sitio)
        if not urls:
            continue
        reg = datos.get(sitio) or {}
        if reg.get("revisado"):
            try:
                if (datetime.fromisoformat(t) - datetime.fromisoformat(reg["revisado"])).total_seconds() < CADA_HORAS * 3600 - 900:
                    continue
            except ValueError:
                pass
        base = urls[0].split("/", 3)
        base = f"{base[0]}//{base[2]}"
        try:
            r = s.get(base + "/robots.txt", timeout=15)
            texto = r.text if r.status_code == 200 else ""
        except Exception as e:
            reg.update({"revisado": t, "error": f"{type(e).__name__}"})
            datos[sitio] = reg
            continue
        rp = RobotFileParser()
        rp.parse(texto.splitlines())
        permitido = {u: rp.can_fetch(USER_AGENT, u) for u in urls}
        h = hashlib.sha1(texto.encode()).hexdigest()[:16]
        if reg.get("hash") and reg["hash"] != h:
            reg["cambiado"] = t
        prohibidas = [u for u, ok in permitido.items() if not ok]
        antes = reg.get("alerta", False)
        if prohibidas and not antes:
            acciones.append({"accion": "abrir", "titulo": titulo_issue(sitio), "cuerpo": (
                f"El robots.txt de **{NOMBRES.get(sitio, sitio)}** ({base}/robots.txt) no permite leer:\n"
                + "\n".join(f"- `{u}`" for u in prohibidas)
                + "\n\nEl buscador respeta esas reglas: conviene desactivar esa fuente en `config.yml` (sección "
                "`sitios`) o quitarla de las búsquedas extra. Este issue se cierra solo si el sitio vuelve a permitirlo.")})
            reg["alerta"] = True
        elif not prohibidas and antes:
            acciones.append({"accion": "cerrar", "titulo": titulo_issue(sitio),
                             "comentario": f"El robots.txt de {NOMBRES.get(sitio, sitio)} vuelve a permitir todas las páginas que usa el buscador."})
            reg["alerta"] = False
        reg.update({"revisado": t, "hash": h, "permitido": permitido, "error": ""})
        datos[sitio] = reg
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return acciones
