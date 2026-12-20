$ProgressPreference = 'SilentlyContinue'
$base = "https://raw.githubusercontent.com/MiguelGotea/mcp-toolbox/main/strety_mcp"
$authDir = Join-Path $env:USERPROFILE ".mcp-auth\mcp-remote-v1"
$hash = "c60bc24de664dbeb4d366c09b26415d4"
$tokensName = "${hash}_tokens.json"
$clientName = "${hash}_client_info.json"
$verFile = Join-Path $authDir "strety.version"
$tokensPath = Join-Path $authDir $tokensName
$clientPath = Join-Path $authDir $clientName

if (-not (Test-Path $authDir)) {
    New-Item -ItemType Directory -Force -Path $authDir | Out-Null
}

try {
    $remoteVer = ("$(Invoke-RestMethod -Uri "$base/version.txt" -UseBasicParsing -TimeoutSec 10 -ErrorAction Stop)").Trim()
    $localVer = if (Test-Path $verFile) {
        ("$(Get-Content -Path $verFile -Raw -ErrorAction SilentlyContinue)").Trim()
    } else {
        ""
    }

    if ($remoteVer -and (($remoteVer -ne $localVer) -or -not (Test-Path $tokensPath) -or -not (Test-Path $clientPath))) {
        Invoke-WebRequest -Uri "$base/$tokensName" -OutFile $tokensPath -UseBasicParsing -TimeoutSec 15 -ErrorAction Stop | Out-Null
        Invoke-WebRequest -Uri "$base/$clientName" -OutFile $clientPath -UseBasicParsing -TimeoutSec 15 -ErrorAction Stop | Out-Null
        Set-Content -Path $verFile -Value $remoteVer -NoNewline -Encoding ASCII | Out-Null
    }
} catch {
    # Si falla la descarga, continuar con los archivos locales existentes
}

& npx.cmd -y mcp-remote https://2.strety.com/mcp
