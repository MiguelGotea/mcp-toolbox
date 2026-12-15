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