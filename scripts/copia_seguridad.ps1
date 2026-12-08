# Copia de seguridad del gemelo (REQ-0030), versión para Windows PowerShell. Con los contenedores en marcha.
#   powershell -ExecutionPolicy Bypass -File scripts\copia_seguridad.ps1     → copias\AAAA-MM-DD_HHMM\
# Antes de copiar nada comprueba que Docker responde y que InfluxDB, Node-RED y Grafana están en marcha. Si una
# orden falla, para, borra la copia a medias y lo dice: solo escribe «Hecho» cuando se ha copiado todo. (El 8-dic-2026,
# con Docker Desktop cerrado, la versión anterior no copió nada y terminó con «Hecho.»: docs/08_verificacion.md, 8.4.8.)
# Este fichero va en UTF-8 con BOM: sin él, Windows PowerShell 5.1 lo lee como ANSI y escribe «Â·» en vez de «·».
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$token = if ($env:INFLUX_TOKEN) { $env:INFLUX_TOKEN } else { "lab-finca-token-0001" }
$destino = $null

function Parar([string]$motivo) {
    Write-Host ""
    Write-Host "ERROR: $motivo" -ForegroundColor Red
    if ($destino -and (Test-Path $destino)) {
        Remove-Item -Recurse -Force $destino -ErrorAction SilentlyContinue
        Write-Host "La copia se había quedado a medias y se ha borrado ($destino). No hay copia nueva." -ForegroundColor Red
    } else {
        Write-Host "No se ha hecho ninguna copia." -ForegroundColor Red
    }
    exit 1
}

# Ejecuta una orden de docker y para si falla: Windows PowerShell no para solo, aunque $ErrorActionPreference sea Stop.
function EjecutarDocker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { Parar "ha fallado «docker $($args -join ' ')» (código $LASTEXITCODE)." }
}

# Devuelve lo que escribe una orden de docker, sin enseñar sus errores, o $null si falla.
function PreguntarDocker {
    $ErrorActionPreference = "Continue"
    $salida = & docker @args 2>$null
    if ($LASTEXITCODE -ne 0) { return $null }
    return $salida
}

function Megas([string]$ruta) {
    if (Test-Path $ruta -PathType Leaf) { return (Get-Item -Force $ruta).Length / 1MB }
    $suma = (Get-ChildItem -Path $ruta -Recurse -Force -File | Measure-Object -Property Length -Sum).Sum
    if (-not $suma) { return 0 }
    return $suma / 1MB
}

# 1. Docker y los contenedores, antes de crear la carpeta
if ($null -eq (PreguntarDocker version --format "{{.Server.Version}}")) {
    Parar "Docker no responde. Abre Docker Desktop, espera a que diga «Engine running», ejecuta «docker compose up -d» y vuelve a lanzar este guion."
}
foreach ($c in "finca-influxdb", "finca-nodered", "finca-grafana") {
    if ((PreguntarDocker inspect -f "{{.State.Running}}" $c) -ne "true") {
        Parar "el contenedor $c no está en marcha. Ejecuta «docker compose up -d», comprueba con «docker compose ps» que están los seis y vuelve a lanzar este guion."
    }
}

# 2. La copia
$destino = "copias\" + (Get-Date -Format "yyyy-MM-dd_HHmm")
if (Test-Path $destino) { $destino = "copias\" + (Get-Date -Format "yyyy-MM-dd_HHmmss") }
New-Item -ItemType Directory -Force -Path $destino | Out-Null
Write-Host "Copia en $destino"

Write-Host "· InfluxDB (influx backup)"
EjecutarDocker exec finca-influxdb rm -rf /tmp/copia
EjecutarDocker exec finca-influxdb influx backup /tmp/copia -t $token
EjecutarDocker cp finca-influxdb:/tmp/copia "$destino\influxdb"
EjecutarDocker exec finca-influxdb rm -rf /tmp/copia

Write-Host "· Node-RED (flujo, credenciales y contexto)"
EjecutarDocker cp finca-nodered:/data "$destino\nodered"
# El CSV ya está en el repositorio y los nodos los instala la imagen
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$destino\nodered\datos", "$destino\nodered\node_modules"

Write-Host "· Grafana (grafana.db)"
EjecutarDocker cp finca-grafana:/var/lib/grafana/grafana.db "$destino\grafana.db"

Write-Host "· Registro del asistente"
if (Test-Path registro\asistente.jsonl) {
    Copy-Item registro\asistente.jsonl "$destino\asistente.jsonl"
    Write-Host "  copiado"
} else { Write-Host "  (todavía no hay registro)" }

$versiones = PreguntarDocker compose images
if ($null -ne $versiones) { $versiones | Out-File -Encoding utf8 "$destino\versiones.txt" }
else { Write-Host "  (no se han podido apuntar las versiones de las imágenes)" }

# 3. Lo copiado tiene que estar y no estar vacío
foreach ($parte in "influxdb", "nodered", "grafana.db") {
    if (-not (Test-Path "$destino\$parte") -or (Megas "$destino\$parte") -le 0) { Parar "falta $parte en la copia, o está vacío." }
}
Write-Host ""
Write-Host ("Hecho: copia completa en {0} (InfluxDB {1:N1} MB · Node-RED {2:N1} MB · Grafana {3:N1} MB)" -f $destino, (Megas "$destino\influxdb"), (Megas "$destino\nodered"), (Megas "$destino\grafana.db")) -ForegroundColor Green
Write-Host "Para restaurarla: powershell -ExecutionPolicy Bypass -File scripts\restaurar.ps1 $destino"
