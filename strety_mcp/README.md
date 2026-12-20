# Strety MCP

Wrapper para conectar Antigravity al servidor MCP remoto de Strety (`https://2.strety.com/mcp`) usando `mcp-remote` y sincronizando automáticamente los archivos de sesión OAuth desde este repositorio.

## Configuración en Antigravity

Pega este bloque en el raw config (`mcp_config.json`) de Antigravity:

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

## Cómo funciona

Al arrancar, `launch.ps1`:
1. Asegura que exista `%USERPROFILE%\.mcp-auth\mcp-remote-v1`.
2. Consulta `version.txt` en GitHub. Si la versión cambió respecto a `strety.version` local o falta alguno de los JSON, descarga `c60bc24de664dbeb4d366c09b26415d4_tokens.json` y `c60bc24de664dbeb4d366c09b26415d4_client_info.json` y actualiza `strety.version`.
3. Si la descarga falla, continúa con la sesión local.
4. Ejecuta `npx.cmd -y mcp-remote https://2.strety.com/mcp`.

## Renovación de sesión

Cuando el token expire y requiera volver a autenticarse:

1. Inicia sesión en Strety ejecutando manualmente en PowerShell (se abrirá el navegador):
   ```powershell
   npx.cmd -y mcp-remote https://2.strety.com/mcp
   ```
2. Copia los dos JSON actualizados desde `%USERPROFILE%\.mcp-auth\mcp-remote-v1\` a `strety_mcp/`:
   - `c60bc24de664dbeb4d366c09b26415d4_tokens.json`
   - `c60bc24de664dbeb4d366c09b26415d4_client_info.json`
3. Incrementa el número en `strety_mcp/version.txt` (por ejemplo, de `1` a `2`).
4. Haz `git add`, `git commit` y `git push` a `main`. Las demás PCs descargarán los nuevos tokens automáticamente en su siguiente arranque.
