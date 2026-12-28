# Versiones

La versión aparece al pie de la página: **Página** es la versión de `docs/index.html` y **Buscador** la del script que hizo el último chequeo (`buscador/__init__.py`). Cada cambio sube el número en ambos lados.

## 1.15.0 · 2026-10-29
- Antigüedad máxima de 48 horas al encontrar un aviso (`antiguedad_maxima_horas`). LinkedIn y Trabajando filtran a 48 h al buscar; Indeed y Google, a su opción más cercana; en todas las fuentes se revisa además la fecha de publicación ("Hace 3 días", "13 de octubre", "2026-10-28"…). Los avisos sin fecha reconocible se admiten.
- Un aviso admitido no desaparece al cumplir 48 horas: sigue visible mientras esté abierto.

## 1.25.0 · 2026-12-28
- Más búsquedas de trabajo remoto: especialista de aplicaciones y especialista clínico de RM para Latinoamérica, y anotación de imágenes médicas (pestaña *Operación remota*). «Especialista de aplicaciones resonancia» se suma a *Industria*.

## 1.24.0 · 2026-12-26
10 ideas de los clasificatorios (tandas 4 y 5).

- **Mercado** (vista nueva):
  - *Quién contrata más* (91): ranking de las empresas que más avisos publican de tu perfil, últimos 60 días y total, con su fuente y si está en el directorio. Tocar una muestra sus avisos. Se guarda en `empresas.json`, aunque los avisos se borren.
  - *Lo que más piden* (96): cuántas descripciones mencionan cada área, especialidad de RM, equipo (marca y teslas) y requisito (experiencia, mención, registro de prestadores, protección radiológica, RCP, IAAS, contraste, RIS/PACS, diplomado, inglés, turnos…).
- **Empresa nueva en tu radar** (95): etiqueta verde en los avisos de empresas que publican por primera vez (por 14 días).
- **Renta estimada** (94): si el aviso no publica renta, se muestra una estimación con la mediana de avisos del mismo tipo de cargo y región (o de todas las regiones si hay pocos), marcada como estimada y con el rango y la cantidad de avisos usados.
- **Buscador con sinónimos** (98): la barra entiende RM = resonancia, TC = scanner, TM = tecnólogo médico, RX, eco, mamo, stgo, conce, jefe = jefatura o coordinador, reemplazo = suplencia…; cada palabra puede estar en cualquier orden.
- **Visto automático** (102): el aviso nuevo que dejas abierto 4 segundos pasa a «Visto». Se apaga en el panel Programa → Jornada → «Visto automático».
- **Compartir aviso** (109): botón en la tarjeta que abre el menú de compartir del teléfono (WhatsApp, correo…) o copia el enlace en el computador.
- **Mi configuración** (119, vista nueva): palabras clave, sitios, perfil, exclusiones, zona, ajustes y búsquedas extra que usa hoy el buscador, en solo lectura, con enlace para editar `config.yml`.
- **Token por vencer** (139): al conectar la sincronización puedes indicar cuándo vence el token (si GitHub lo informa, se toma solo); 10 días antes la página avisa.
- **Robots vigilados** (143): una vez al día se revisa el robots.txt de cada sitio que se consulta; si deja de permitir alguna de las páginas que usa el buscador, se abre un issue (y se cierra si vuelve a permitirlo).
- Los nombres de empresa con «&amp;» se corrigen, y las empresas genéricas («Importante empresa de…») no entran al ranking.

## 1.23.2 · 2026-12-26
- Descripciones de Laborum y BNE: sus fichas se arman con JavaScript, así que el lector guardaba «You need to enable JavaScript to run this app» o el menú del sitio («Iniciar sesión / Crear cuenta»). Ahora la descripción se toma directo de la búsqueda de cada sitio, que ya trae el texto completo.
- El lector de fichas descarta textos basura (mensajes de JavaScript o cookies, solo el menú, casi sin palabras) y en cada chequeo limpia los que ya estaban guardados.
- Chequeos que se cruzan: cada chequeo parte de la versión más reciente del repositorio y, si otro guardó datos entretanto, guarda los suyos sin fallar (antes el segundo fallaba al guardar).

## 1.23.1 · 2026-12-22
- Radar de resonadores: ahora usa la API pública de GDELT (noticias de medios chilenos de los últimos 45 días). Google Noticias no permite leer su RSS de forma automática (robots.txt), así que en el primer chequeo de la 1.23.0 el radar quedó vacío. Se registra cuántos titulares revisó (`radar_revisados`) y el filtro acepta más formas de anunciar un equipo nuevo (habilita, pone en marcha, moderniza…). GDELT limita las consultas desde los servidores de GitHub: se hace una sola por ciclo y, si la rechaza, se reintenta en el chequeo siguiente.

## 1.23.0 · 2026-12-22
24 ideas de los clasificatorios (tandas 1 a 3).

**Más fuentes y caminos**
- Búsquedas extra en pestañas propias, aparte de la cola principal (config.yml → `busquedas_extra`), cada una con sus palabras, su perfil y su zona, revisadas cada 6 o 12 horas:
  - *Otros caminos*: docencia, investigación clínica, instructor de cursos, consultoría y pasantías en imagenología (ideas 5, 68, 70, 71, 72).
  - *Operación remota*: tecnólogo remoto y operación de resonadores a distancia, en cualquier lugar (6).
  - *Turnos extra*: reemplazos, turnos y part time en el Maule (34). La pestaña muestra también los avisos de la cola principal que calzan.
  - *Extranjero*: resonancia en España, vía Indeed España (36).
  - *Industria*: especialista de aplicaciones o de producto en fabricantes, distribuidores, software de imágenes y medios de contraste (2, 65, 66, 69).
- El perfil reconoce avisos en inglés: MRI/MR technologist, radiographer, application specialist, clinical specialist… (90).
- Las palabras clave principales no cambiaron; las nuevas búsquedas van solo en sus grupos.

**Directorio** (vista nueva; 63, 76, 1, 3, 62)
- 59 centros, servicios de salud, universidades y empresas del rubro de Santiago a Valdivia (`directorio.yml`), con enlaces para buscar su página de empleo o concursos, mapa, LinkedIn y opiniones de trabajadores.
- Por cada centro puedes anotar su resonador (marca y teslas), una nota y la dirección de su página de empleo. Con la sincronización conectada, el buscador vigila esa página y abre un issue solo si el texto nuevo parece un cargo o concurso. Si un aviso menciona el resonador en su descripción, se muestra.
- Congresos y jornadas: Congreso Chileno de Radiología, CAIB e ISMRM, con su mes habitual.

**Oportunidades antes del aviso** (vista nueva; 31, 33)
- Licitaciones activas de Mercado Público sobre resonancia, imagenología, telerradiología o equipos. Requiere un ticket gratuito de la API de ChileCompra (se pide con Clave Única en https://www.chilecompra.cl/api/), guardado como secreto del repositorio. En PowerShell, en tu PC:
  1. `winget install --id GitHub.cli` (solo la primera vez; luego cierra y abre PowerShell)
  2. `gh auth login` (elige GitHub.com → HTTPS → Login with a web browser)
  3. `gh secret set MERCADOPUBLICO_TICKET -R cgolivaresv/buscador_trabajo_tm` y pega el ticket cuando lo pida.
- Radar de resonadores: noticias recientes de centros que instalan o inauguran un resonador (Google Noticias), destacando las de tu zona.

**Decidir mejor**
- Filtro de jornada en el panel Programa: reemplazo, turnos, part time, honorarios, fin de semana, jornada completa, indefinido y plazo fijo; cada uno se puede ocultar o resaltar (10).
- Aviso republicado: si una empresa vuelve a publicar el mismo cargo con otro enlace, se marca «Republicado · 2.ª vez» con la fecha original (11).
- Ficha de empresa en la tarjeta del aviso: datos del directorio, resonador, otros avisos de la misma empresa y enlaces rápidos (18).
- Rentas observadas (vista nueva): mediana y rango de las rentas publicadas, por región y tipo de cargo, guardadas en `rentas.json` aunque el aviso se borre (26).

**Técnico**
- Cada aviso lleva región, tipo de jornada, categoría de cargo y renta en pesos, calculados en cada chequeo.
- Cambiar el archivo `.github/chequeo-ahora` lanza un chequeo a cualquier hora (para probar cambios). El chequeo puede durar hasta 30 minutos.
- 17 pruebas nuevas (67 en total).

## 1.22.1 · 2026-12-11
- Chequeos cada 2 horas en vez de cada hora: 7:17, 9:17 … 21:17 (hora de Chile), 8 al día. El horario de respaldo de GitHub también pasó a cada 2 horas.

## 1.22.0 · 2026-12-11
- Reloj de chequeos: desde el 23-nov GitHub ejecutaba el horario programado solo 1 a 3 veces al día (lo hace con las cuentas gratuitas cuando sus servidores están cargados). Un nuevo flujo, "Reloj de chequeos", lanza "Buscar avisos" cada hora (minuto 17, de 7:00 a 22:00 en Chile) y se relanza a sí mismo cada ~5 horas; los lanzamientos internos no sufren ese recorte. El horario de GitHub queda como respaldo.

## 1.21.1 · 2026-11-01
- Descripción completa: si la ficha falla por un error pasajero, se reintenta en los chequeos siguientes (hasta 3 veces) en vez de darla por perdida.

## 1.21.0 · 2026-11-01
- Nueva fuente: LinkedIn a través de tus alertas por correo (no se consulta LinkedIn). Una tarea programada diaria (6:47) lee los correos nuevos de LinkedIn en tu Gmail, extrae cargo, empresa, ubicación y enlace, y los deja en `docs/data/importados.json`; el chequeo los pasa por los mismos filtros. Los correos no se guardan en el repositorio.

## 1.20.0 · 2026-11-01
- Nueva fuente: Bolsa Nacional de Empleo (BNE, SENCE), mediante su búsqueda pública. Trae cargo, empresa, comuna y región, rango de renta, jornada, fecha y descripción. Ahí publican hospitales, Servicios de Salud y centros vía OMIL.

## 1.19.0 · 2026-11-01
- Descripción completa: se lee la ficha de cada aviso nuevo (hasta 20 por chequeo, respetando el robots.txt de cada sitio) con Trafilatura o los datos estructurados del aviso. Si la descripción menciona resonancia, un aviso de título genérico pasa a ⭐ prioritario ("por descripción"). También completa renta, jornada, contrato y fecha de cierre. La tarjeta muestra la descripción.
- Chiletrabajos: barrido completo cada 4 horas con su RSS público (todos los avisos del sitio, con fecha exacta); en los demás chequeos, la búsqueda normal. El feed pesa ~19 MB, por eso no se descarga cada hora.
- LinkedIn desactivado: su robots.txt prohíbe el acceso automatizado sin permiso, y no había aportado avisos que pasaran el perfil y la zona.

## 1.18.0 · 2026-10-30
Revisión de integridad: desde el 29-oct 18:54 no entraba ningún aviso nuevo.
- Trabajando.cl: los avisos se piden ordenados por fecha de publicación (antes, por relevancia: siempre los mismos, algunos de septiembre).
- Chiletrabajos: no encuentra frases de 3 palabras y mostraba su listado general (choferes, guardias…). Se agrega la palabra clave amplia "tecnólogo médico", que sí trae avisos frescos aquí y en Computrabajo; el perfil filtra el resto. Además, ahora se lee la fecha de cada aviso.
- Perfil: "Tecnólogo/a Médico/a" y "Tecnólogo(a) Médico(a)" ahora calzan con "tecnólogo médico" (antes se descartaban por el "/a").

## 1.17.1 · 2026-10-30
- Google Empleos desactivado: desde los servidores de GitHub responde sin el panel de empleos (0 resultados en todos los chequeos del 29 y 30 de octubre).

## 1.17.0 · 2026-10-30
- Celular: desliza un aviso hacia la izquierda para descartarlo al instante. Aparece "Aviso descartado · Deshacer" por 6 segundos. El desplazamiento vertical de la lista sigue funcionando normal.
- Al descartar desde la tarjeta (Descartar o Descartar empresa), la tarjeta se cierra sola; en el computador se pasa al siguiente aviso de la cola.
- "RM" ya no marca un aviso como prioritario: en los títulos suele significar Región Metropolitana (por ejemplo, un aviso de kinesiólogos). Siguen siendo prioritarios resonancia, resonador, RMN, MRI y MR.

## 1.16.0 · 2026-10-29
- Panel de fuentes: el número es ahora cuántos avisos de esa fuente hay en tu lista (antes era lo que trajo el sitio, aunque se descartara todo). Al pasar el cursor se ven los resultados del sitio y por qué se descartaron.
- El buscador registra por fuente los descartes por motivo (perfil, zona, exclusión, empresa descartada, antigüedad) y una muestra de títulos descartados. Si filtras por una fuente sin avisos, la página explica por qué y muestra ejemplos.
- El filtro por fuente incluye los avisos que también aparecen en ella ("También en…").

## 1.15.1 · 2026-10-29
- El límite de 48 horas solo se aplica a los avisos nuevos: los ya guardados no se borran por antigüedad, tengan o no alguna marca.

## 1.14.1 · 2026-10-29
- Google Empleos: la consulta usa el formato que espera JobSpy ("… jobs near Chile in the last week"). Si falla, el error indica si Google bloqueó la consulta o pidió aceptar cookies.
- Trabajando.cl: una búsqueda sin avisos ya no se muestra como error.

## 1.14.0 · 2026-10-29
- Seguimiento de postulaciones: etapas Postulé, Entrevista y Oferta (vista "En proceso"), nota por aviso e historial de cambios con fecha.
- Sincronización entre dispositivos: las marcas se guardan en `docs/data/marcas.json` del repositorio, mediante un token de GitHub que se conecta una vez por dispositivo (botón en la barra inferior). Sin token, la página funciona igual y guarda las marcas en el navegador; al conectar, se suben.
- "Descartar empresa": deja de mostrar y notificar avisos de esa empresa; se puede restaurar desde el panel Programa.
- El buscador usa las marcas: no notifica republicaciones (mismo cargo y empresa) de avisos descartados, conserva los avisos en proceso aunque ya no aparezcan en los sitios, y abre un issue "📌 Seguimiento" cuando una postulación lleva 7 días sin cambios.

## 1.13.0 · 2026-10-29
- Cada palabra clave con tildes se busca también sin tildes ("tecnologo medico") en Computrabajo, Chiletrabajos, Trabajando.cl y Laborum, por si su buscador las distingue. Configurable en `sin_tildes_en`. En LinkedIn, Indeed y Google no se duplica, porque ya ignoran las tildes.

## 1.12.0 · 2026-10-29
- Nueva interfaz estilo consola de resonancia: tonos negros, grises y naranjo. Barra superior de estado (último chequeo, nuevos, zona, fuentes activas y hora), panel "Programa" con vistas, fuentes, palabras clave y páginas vigiladas, "Cola de avisos" al centro y "Tarjeta del aviso" con sus parámetros a la derecha, más barra de estado con las versiones.
- Se navega la cola con las flechas del teclado; Enter o doble clic abren el aviso. Clic en una fuente filtra por ella.
- En tablet y celular la tarjeta se abre como hoja lateral; en celular, las vistas quedan en una franja deslizable y el resto del programa se despliega con el botón "Programa".

## 1.11.0 · 2026-10-29
- Alerta de salud: si un sitio pasa 24 horas sin entregar avisos, se abre un issue "⚠️ Buscador: …" con los errores; se cierra solo cuando el sitio se recupera.
- Pruebas automáticas (26, sin conexión) que corren en cada cambio del código (Actions → Pruebas).
- Nuevo sitio: Google Empleos, vía JobSpy (reúne avisos de portales menores y páginas propias de empresas).
- Vigilancia de páginas: lista `vigilar` en config.yml con páginas de "trabaja con nosotros"; si cambian, se abre un issue con el texto nuevo. Respeta el robots.txt de cada sitio. Se muestran en "Qué se está buscando".

## 1.10.0 · 2026-10-29
- Nuevo sitio: Laborum (laborum.cl), mediante la misma API que usa su buscador.
- Empleos Públicos: su robots.txt no permite revisión automática del servicio de avisos, así que no se incluye; la página tiene un acceso directo al portal.
- Diagnóstico de fuentes generalizado (Actions → Diagnóstico de fuentes).

## 1.9.0 · 2026-10-29
- Detalle del aviso cuando el sitio lo muestra: renta, jornada (part time, turnos 7x7…), tipo de contrato (reemplazo, indefinido…) y fecha de cierre.
- Duplicados entre sitios: el mismo aviso (mismo cargo y empresa) publicado en varios portales aparece una sola vez, con enlaces "También en…". Sin empresa conocida no se agrupa, para no juntar avisos distintos.
- Avisos cerrados: si pasó la fecha de cierre, se mueven a la pestaña "Cerrados". Si un aviso no aparece en las búsquedas hace 4 días o más, se indica y se muestra al final (puede seguir abierto: algunos sitios solo muestran avisos recientes).
- El issue de avisos nuevos omite duplicados e incluye renta, jornada y los otros sitios donde aparece.

## 1.8.0 · 2026-10-29
- Se registra, por palabra clave y por sitio, cada aviso encontrado y si resultó útil (afín o prioritario) o se descartó, en `docs/data/estadisticas.json`. Sirve para medir qué palabras aportan avisos útiles.

## 1.7.0 · 2026-10-29
- Palabras clave basadas en el CV: resonancia, imagenología, scanner, radiología, especialista de aplicaciones, coordinación y jefatura de imagenología.
- Perfil objetivo: cada aviso se clasifica como ⭐ prioritario (resonancia) o afín (imagenología, TC, radiología, fabricantes de equipos). Con `solo_afines: true` se descarta el resto. La página los ordena primero y tiene la pestaña "Prioritarios"; el issue también los marca.
- Zona de interés de Santiago a Valdivia (RM, O'Higgins, Maule, Ñuble, Biobío, Araucanía y Los Ríos). Los avisos que solo indican comuna o "Chile" se mantienen.
- La configuración se vuelve a aplicar al historial en cada chequeo, y los datos de cada aviso se refrescan con lo último que muestra el sitio.
- Computrabajo: la ubicación ya no se confunde con la nota de la empresa ("4,2").
- Las ciudades fuera de zona también se detectan en el título ("…para Calama").
- Los fabricantes de equipos (Siemens, GE, Philips…) cuentan como afines solo para cargos técnico-clínicos.
- Nuevas exclusiones: técnico en imagen*, técnico radiólogo, administrativ*, ginecolog*.

## 1.6.0 · 2026-10-29
- Palabras clave definitivas (8 términos en 4 grupos: resonancia, imagenología y TC, especialista de aplicaciones, jefatura).
- Exclusiones: TENS, técnico en enfermería, auxiliar, laboratorio, banco de sangre, oftalmología, otorrino. Se comparan por palabra completa ("TENS" ya no descarta "intensivo"), aceptan * como prefijo y también limpian el historial.

## 1.5.0 · 2026-10-29
- Chequeo cada hora entre 7:00 y 22:00 hora de Chile (antes cada 2 horas, día y noche). Se ajusta solo al horario de verano e invierno.

## 1.4.0 · 2026-10-29
- Nuevo sitio: Indeed Chile (cl.indeed.com), mediante la librería JobSpy.
- Trabajando.cl: si el servicio JSON no trae ofertas, se buscan en el sitemap de ofertas vigentes (últimos 30 días); si tampoco hay, en la página de búsqueda. Cuando todo falla, la página muestra qué se intentó.

## 1.3.0 · 2026-10-29
- La página ya no hace scroll: encabezado, filtros y pie quedan fijos y solo se desplaza la lista de avisos.
- "Qué se está buscando" se puede plegar; parte abierto solo en pantallas grandes.

## 1.2.0 · 2026-10-29
- Número de versión al pie de la página.

## 1.1.0 · 2026-10-29
- Trabajando.cl: los avisos se leen desde su servicio JSON interno.
- Diagnóstico manual para Trabajando.cl (Actions → Diagnóstico Trabajando).

## 1.0.0 · 2026-10-29
- Primera versión: LinkedIn, Computrabajo, Chiletrabajos y Trabajando.cl cada 2 horas, página en GitHub Pages e issue con los avisos nuevos.
