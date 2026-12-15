# Calendario Outlook + CalDAV (Hostinger) para Claude

MCP (Model Context Protocol) que permite a Claude Desktop **crear, importar y listar eventos** en un calendario CalDAV (probado con el calendario de Hostinger Mail). Combinado con el complemento **CalDAV Synchronizer**, esos eventos aparecen también en **Outlook Classic**.

## Para qué sirve

- Que Claude cree citas y reuniones a partir de una invitación recibida por correo.
- Ver esas citas en Outlook Classic, en la web de Hostinger y en el celular o reloj, todo sincronizado.
- Usarlo desde cualquier PC, sin depender de un archivo local de Outlook.

## Cómo funciona (arquitectura)

```
Claude Desktop ──(MCP)──> servidor CalDAV (este repo) ──> Calendario Hostinger (nube)
                                                               │
                                                               ▼
                                      Outlook Classic <── CalDAV Synchronizer
```

1. Claude llama al MCP, que escribe el evento en el calendario de Hostinger por CalDAV.
2. CalDAV Synchronizer (dentro de Outlook) trae ese evento a una carpeta de calendario de Outlook, y también sube a Hostinger lo que crees en Outlook.

### Por qué hace falta CalDAV Synchronizer

Outlook Classic conectado a Hostinger por IMAP solo maneja **correo**. No habla CalDAV de forma nativa, así que el calendario de Hostinger y el de Outlook ("Calendario (Solo este PC)") son mundos separados. El complemento es el puente entre ambos.

> Un MCP de correo IMAP/SMTP (por ejemplo `mcp-mail-server`) tampoco puede crear citas en Outlook: solo conoce el correo.

## Requisitos

| Requisito | Dónde obtenerlo |
|---|---|
| Claude Desktop | https://claude.ai/download |
| Python 3.10 o superior | https://www.python.org/downloads/ |
| `uv` (gestor que ejecuta el MCP sin instalar a mano) | https://docs.astral.sh/uv/getting-started/installation/ |
| Git | https://git-scm.com/downloads |
| Outlook Classic (solo si quieres ver los eventos en Outlook) | Incluido en Microsoft Office / Microsoft 365 |
| CalDAV Synchronizer (solo para Outlook) | https://caldavsynchronizer.org |
| Una cuenta de correo Hostinger con calendario | Panel de Hostinger Mail |

Comprobar que `uv` quedó instalado (en PowerShell):

```powershell
uv --version
```

## Parte 1: Datos de conexión CalDAV de Hostinger

1. Entra al calendario web de Hostinger: https://calendar.hostinger.com
2. Ve a **Settings > Connect apps & devices**.
3. En "Choose your calendar app" elige **Another app**. En el paso 3 verás estos datos:

| Dato | Valor |
|---|---|
| URL completa CalDAV | `https://calendar.hostinger.com/dav` |
| Servidor | `calendar.hostinger.com` |
| Ruta | `/dav` |
| Puerto | `443` (SSL/TLS habilitado) |
| Usuario | tu correo completo de Hostinger |
| Contraseña | la contraseña de tu buzón |

## Parte 2: Estructura del repositorio

```
mcp-toolbox/
└── calendario_outlook_caldav/
    ├── pyproject.toml
    ├── README.md
    └── caldav_mcp/
        ├── __init__.py      (archivo vacío)
        └── server.py
```

### `pyproject.toml`

```toml
[project]
name = "caldav-mcp"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["mcp", "caldav"]

[project.scripts]
caldav-mcp = "caldav_mcp.server:main"

[build-system]
requires = ["setuptools"]
build-backend = "setuptools.build_meta"
```

### `caldav_mcp/server.py`

```python
import os
from datetime import datetime
from zoneinfo import ZoneInfo
import caldav
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("calendario-pitaya")
TZ = ZoneInfo(os.environ.get("CALDAV_TZ", "America/Managua"))

def _cal():
    client = caldav.DAVClient(
        url=os.environ["CALDAV_URL"],
        username=os.environ["CALDAV_USER"],
        password=os.environ["CALDAV_PASS"],
    )
    cals = client.principal().calendars()
    nombre = os.environ.get("CALDAV_CALENDAR")
    if nombre:
        return next(c for c in cals if c.name == nombre)
    return cals[0]

def _dt(s: str) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)

@mcp.tool()
def listar_calendarios() -> str:
    """Muestra los nombres de los calendarios disponibles."""
    client = caldav.DAVClient(url=os.environ["CALDAV_URL"],
                              username=os.environ["CALDAV_USER"],
                              password=os.environ["CALDAV_PASS"])
    return "\n".join(c.name or "(sin nombre)" for c in client.principal().calendars())

@mcp.tool()
def crear_evento(asunto: str, inicio: str, fin: str,
                 lugar: str = "", notas: str = "") -> str:
    """Crea un evento. Fechas ISO, hora de Managua por defecto: 2026-12-15T09:00"""
    _cal().save_event(dtstart=_dt(inicio), dtend=_dt(fin),
                      summary=asunto, location=lugar, description=notas)
    return f"Evento creado: {asunto}"

@mcp.tool()
def importar_ics(contenido_ics: str) -> str:
    """Guarda un evento a partir del texto de un .ics (invitación por correo)."""
    _cal().save_event(contenido_ics)
    return "Evento importado"

@mcp.tool()
def listar_eventos(desde: str, hasta: str) -> str:
    """Lista eventos entre dos fechas ISO."""
    evs = _cal().search(start=_dt(desde), end=_dt(hasta), event=True, expand=True)
    out = []
    for e in evs:
        c = e.icalendar_component
        out.append(f"{c.get('dtstart').dt} - {c.get('summary')} ({c.get('location', '')})")
    return "\n".join(sorted(out)) or "Sin eventos"

def main():
    mcp.run()

if __name__ == "__main__":
    main()
```

## Parte 3: Instalar el MCP en Claude Desktop

### Herramientas que expone

| Herramienta | Qué hace |
|---|---|
| `listar_calendarios` | Muestra los calendarios disponibles en la cuenta |
| `crear_evento` | Crea un evento (asunto, inicio, fin, lugar, notas) |
| `importar_ics` | Guarda un evento a partir del texto de un `.ics` |
| `listar_eventos` | Lista eventos entre dos fechas |

Las fechas se escriben en formato ISO, por ejemplo `2026-12-15T09:00`. Si no llevan zona horaria, se asume la de `CALDAV_TZ`.

### Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `CALDAV_URL` | Sí | `https://calendar.hostinger.com/dav` |
| `CALDAV_USER` | Sí | Tu correo completo |
| `CALDAV_PASS` | Sí | Contraseña del buzón |
| `CALDAV_TZ` | No | Zona horaria (por defecto `America/Managua`) |
| `CALDAV_CALENDAR` | No | Nombre del calendario a usar si hay varios |

### Opción A: ejecutar directo desde el repositorio (recomendada)

1. En Claude Desktop abre **Settings > Developer > Edit Config**. Se abre `claude_desktop_config.json` (en Windows suele estar en `%APPDATA%\Claude\`).
2. Dentro de `"mcpServers"` agrega:

```json
"calendario-pitaya": {
  "command": "uvx",
  "args": [
    "--from",
    "git+https://github.com/MiguelGotea/mcp-toolbox#subdirectory=calendario_outlook_caldav",
    "caldav-mcp"
  ],
  "env": {
    "CALDAV_URL": "https://calendar.hostinger.com/dav",
    "CALDAV_USER": "tu_correo@tudominio.com",
    "CALDAV_PASS": "TU_CONTRASEÑA",
    "CALDAV_TZ": "America/Managua"
  }
}
```

3. Guarda el archivo y **cierra Claude Desktop por completo** (también desde la bandeja del sistema) y vuelve a abrirlo.

Si el repositorio es privado, la PC debe tener acceso a GitHub (por ejemplo con `gh auth login` o una clave SSH configurada).

### Opción B: ejecutar un archivo local (para probar antes de subir al repo)

```powershell
pip install mcp caldav
```

```json
"calendario-pitaya": {
  "command": "python",
  "args": ["C:\\ruta\\a\\caldav_mcp\\server.py"],
  "env": {
    "CALDAV_URL": "https://calendar.hostinger.com/dav",
    "CALDAV_USER": "tu_correo@tudominio.com",
    "CALDAV_PASS": "TU_CONTRASEÑA"
  }
}
```

### Probar el MCP

En un chat nuevo de Claude Desktop:

1. "Ejecuta `listar_calendarios`" → debe mostrar el calendario de Hostinger.
2. "Crea un evento de prueba mañana a las 10:00 con duración de 1 hora" → debe aparecer en la web de Hostinger.

## Parte 4: Ver los eventos en Outlook Classic (CalDAV Synchronizer)

1. Descarga e instala **CalDAV Synchronizer** desde https://caldavsynchronizer.org. Cierra y vuelve a abrir Outlook.
2. **Recomendado:** crea primero una carpeta de calendario nueva en Outlook (por ejemplo "Pitaya") para probar sin mezclar con el calendario que ya usas.
3. En la cinta de Outlook abre la pestaña **CalDAV Synchronizer > Synchronization Profiles**.
4. Agrega un perfil nuevo de tipo **Generic CalDAV/CardDAV**.
5. Configura:

| Campo | Valor |
|---|---|
| DAV URL | `https://calendar.hostinger.com/dav` |
| Username | tu correo completo |
| Password | contraseña del buzón |
| Outlook folder | la carpeta de calendario elegida (ej. "Pitaya") |
| Synchronization mode | **Two-way** (bidireccional) |
| Intervalo | cada 1 a 5 minutos |
| Synchronize items immediately after change | **Activado** (sube a Hostinger los cambios hechos en Outlook en segundos) |

6. Usa **Test or discover settings** para que el complemento encuentre el calendario de Hostinger y selecciónalo.
7. Pulsa **Synchronize now**. Los eventos de Hostinger deben aparecer en la carpeta de Outlook.

### Qué esperar

- Un evento creado por el MCP o en la web de Hostinger aparece en Outlook al próximo ciclo del intervalo (1 a 5 minutos).
- Un evento creado en Outlook sube a Hostinger casi de inmediato (por la opción de sincronizar tras cada cambio).
- **Outlook Classic debe estar abierto** para que la sincronización ocurra.

## Flujo para invitaciones recibidas por correo

1. La invitación llega por correo, normalmente con un archivo `.ics` adjunto.
2. Claude lee el correo con el conector de correo que uses.
3. Con `importar_ics` (si se obtiene el contenido del `.ics`) o con `crear_evento` (pasando fecha, hora y lugar leídos del correo), Claude guarda el evento en Hostinger.
4. CalDAV Synchronizer lo trae a Outlook.

> Nota: depende de que el conector de correo pueda entregar el contenido del adjunto. Si no puede, basta con pasarle a `crear_evento` los datos de la reunión.

## Solución de problemas

| Problema | Qué revisar |
|---|---|
| Claude no muestra la herramienta | Cierra Claude Desktop por completo y ábrelo de nuevo. Revisa que el JSON sea válido (comas y llaves). |
| `uvx` no se reconoce | `uv` no está instalado o hay que reiniciar la terminal/PC después de instalarlo. |
| Error de autenticación | Verifica usuario (correo completo) y contraseña del buzón. Prueba entrar a calendar.hostinger.com con esos datos. |
| `listar_calendarios` devuelve vacío | Confirma que la URL es `https://calendar.hostinger.com/dav` y que el calendario existe en la web. |
| Hay varios calendarios y usa el equivocado | Define `CALDAV_CALENDAR` con el nombre exacto que devuelve `listar_calendarios`. |
| Las citas aparecen corridas de hora | Revisa `CALDAV_TZ` y la zona horaria configurada en Outlook y en Hostinger. |
| Eventos duplicados en Outlook | Pasa a un perfil con una carpeta de prueba vacía y revisa el modo de sincronización antes de usar el calendario principal. |
| No sincroniza con Outlook | Outlook Classic debe estar abierto. En CalDAV Synchronizer usa "Test or discover settings" para validar la conexión. |
| No se ven los eventos en Outlook "nuevo" | CalDAV Synchronizer funciona solo en **Outlook Classic**. |

## Seguridad

- **Nunca subas tu contraseña al repositorio.** Va solo en el bloque `env` del `claude_desktop_config.json` de cada PC.
- Mantén el repositorio **privado** si contiene configuraciones propias de tu empresa.
- Si sospechas que la contraseña se expuso, cámbiala desde el panel de Hostinger y actualiza la configuración en cada PC.
- Si Hostinger ofrece contraseñas de aplicación o accesos específicos, es preferible usarlos en lugar de la contraseña principal del buzón.

## Alternativa que no se recomienda: script COM de Outlook

Existe la posibilidad de automatizar directamente el calendario local "Solo este PC" de Outlook Classic con `pywin32`. Funciona solo en Windows, requiere Outlook abierto y cada PC vería únicamente su propio calendario local. La combinación CalDAV + CalDAV Synchronizer evita esas limitaciones.

## Ideas para mejorar

- Herramientas para **editar** y **eliminar** eventos.
- Soporte de asistentes e invitaciones.
- Recordatorios (alarmas) en los eventos creados.
- Lectura de varios calendarios a la vez.