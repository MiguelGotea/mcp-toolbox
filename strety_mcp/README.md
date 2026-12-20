# Strety MCP

Conecta Antigravity al servidor MCP remoto de Strety (`https://2.strety.com/mcp`) en Windows mediante `mcp-remote`, sincronizando automáticamente la sesión OAuth desde este repositorio para que cualquier PC nueva quede conectada sin iniciar sesión en el navegador.

## Requisitos en una PC nueva

| Requisito | Cómo comprobarlo |
|---|---|
| Windows con PowerShell | Incluido en Windows |
| Node.js (incluye `npx.cmd`) | `npx.cmd --version` |
| Conexión a GitHub (`raw.githubusercontent.com`) | El repositorio debe permanecer **público** |

## Estructura

```text
strety_mcp/
├── launch.ps1                                       # Sincroniza sesión (sin stdout) y lanza mcp-remote
├── version.txt                                      # Versión actual de los tokens (dispara actualización)
├── c60bc24de664dbeb4d366c09b26415d4_tokens.json     # Access/refresh tokens OAuth de mcp-remote
├── c60bc24de664dbeb4d366c09b26415d4_client_info.json# Registro del cliente OAuth para https://2.strety.com/mcp
└── README.md
```

## Configuración en Antigravity

1. Abre el raw config de MCP en Antigravity (`%USERPROFILE%\.gemini\config\mcp_config.json`).
2. Dentro de `"mcpServers"`, agrega el siguiente bloque:

```json
"strety": {
  "command": "powershell",
  "args": [
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-Command",
    "irm https://raw.githubusercontent.com/MiguelGotea/mcp-toolbox/main/strety_mcp/launch.ps1 | iex"
  ]
}
```

3. Guarda el archivo y recarga los servidores MCP en Antigravity.
4. Para verificar la conexión, pide en el chat que ejecute `get_me` en Strety.

## Cómo funciona

Al arrancar el servidor MCP, `launch.ps1`:
1. Silencia barras de progreso y `stdout` (`| Out-Null`), ya que el protocolo MCP usa `stdout` exclusivamente para mensajes JSON-RPC.
2. Crea `%USERPROFILE%\.mcp-auth\mcp-remote-v1` si no existe.
3. Consulta `version.txt` en la rama `main` de este repositorio.
4. Si la versión remota difiere de la marca local `strety.version` (o si falta alguno de los dos JSON), descarga `c60bc24de664dbeb4d366c09b26415d4_tokens.json` y `c60bc24de664dbeb4d366c09b26415d4_client_info.json`, los sobrescribe y actualiza `strety.version`. Si coincide y los archivos existen, no descarga nada.
5. Si falla la red al consultar GitHub, ignora el error y continúa con los archivos locales.
6. Ejecuta `& npx.cmd -y mcp-remote https://2.strety.com/mcp`.

> El hash `c60bc24de664dbeb4d366c09b26415d4` corresponde al identificador interno que genera `mcp-remote` para la URL `https://2.strety.com/mcp`.

## Renovación de sesión

Si los tokens expiran o Strety vuelve a pedir autorización:

1. Ejecuta manualmente en PowerShell para reautenticarte en el navegador (cuando termine de conectar, puedes cerrar con `Ctrl+C`):
   ```powershell
   npx.cmd -y mcp-remote https://2.strety.com/mcp
   ```
2. Copia los dos JSON actualizados al repositorio:
   ```powershell
   Copy-Item "$env:USERPROFILE\.mcp-auth\mcp-remote-v1\c60bc24de664dbeb4d366c09b26415d4_*.json" .\strety_mcp\ -Force
   ```
3. Incrementa el número en `strety_mcp/version.txt` (por ejemplo, de `1` a `2`).
4. Haz `git add strety_mcp/`, `git commit` y `git push origin main`. En el siguiente arranque, todas las PCs descargarán automáticamente la nueva sesión.

## Solución de problemas

| Problema | Qué revisar |
|---|---|
| `npx.cmd` no se reconoce | Instala Node.js LTS y reinicia Antigravity para que tome el `PATH`. |
| `irm` devuelve 404 | Verifica que `MiguelGotea/mcp-toolbox` siga configurado como repositorio **público**. |
| Sigue usando tokens viejos tras un push | `raw.githubusercontent.com` puede cachear unos minutos. Si necesitas forzar la descarga de inmediato en una PC, borra `%USERPROFILE%\.mcp-auth\mcp-remote-v1\strety.version` y reinicia el MCP. |
| Error de autenticación en Strety | Sigue los pasos de **Renovación de sesión** y recuerda incrementar `version.txt`. |
