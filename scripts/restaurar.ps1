# Restaura una copia hecha con scripts\copia_seguridad.ps1 (REQ-0030). Sobrescribe los datos actuales.
#   powershell -ExecutionPolicy Bypass -File scripts\restaurar.ps1 copias\AAAA-MM-DD_HHMM
# Antes de tocar nada comprueba que la copia está completa y que Docker y los contenedores están en marcha. Si una
# orden falla, para y dice qué se ha restaurado ya: nunca escribe «Hecho» después de un error.
# Este fichero va en UTF-8 con BOM, para que Windows PowerShell 5.1 lea bien los acentos.
param([Parameter(Mandatory = $true)][string]$Origen)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$token = if ($env:INFLUX_TOKEN) { $env:INFLUX_TOKEN } else { "lab-finca-token-0001" }
$Origen = $Origen.TrimEnd("\", "/")
$hecho = @()
$grafanaParada = $false

function Parar([string]$motivo) {
    Write-Host ""
    Write-Host "ERROR: $motivo" -ForegroundColor Red
    if ($hecho.Count -eq 0) { Write-Host "No se ha restaurado nada." -ForegroundColor Red }
    else { Write-Host ("Ya restaurado: {0}. El resto, no: vuelve a lanzar la restauración cuando esté arreglado." -f ($hecho -join ", ")) -ForegroundColor Red }
    if ($grafanaParada) { Write-Host "Vuelvo a arrancar Grafana."; & docker compose start grafana }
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

# 1. La copia, Docker y los contenedores, antes de preguntar
if (-not (Test-Path $Origen -PathType Container)) {
    # 9-dic-2026: «copias\2026-12-09_XXXX» (sin cambiar la hora) decía «incompleta: falta influxdb». Ahora dice cuáles hay.
    $hay = @(Get-ChildItem -Path copias -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending |
             Where-Object { (Test-Path (Join-Path $_.FullName "influxdb")) -and (Test-Path (Join-Path $_.FullName "nodered")) -and (Test-Path (Join-Path $_.FullName "grafana.db")) } |
             Select-Object -First 5 | ForEach-Object { Join-Path "copias" $_.Name })
    $lista = if ($hay.Count -gt 0) { "Copias completas que hay, la más reciente primero: " + ($hay -join ", ") + "." }
             else { "No hay ninguna copia completa en la carpeta copias: haz una con scripts\copia_seguridad.ps1." }
    Parar "no existe la copia $Origen. Escribe la carpeta que dijo la copia al terminar («Para restaurarla: ...»). $lista"
}
foreach ($parte in "influxdb", "nodered", "grafana.db") {
    if (-not (Test-Path "$Origen\$parte")) { Parar "la copia $Origen está incompleta: falta $parte." }
}
if ($null -eq (PreguntarDocker version --format "{{.Server.Version}}")) {
    Parar "Docker no responde. Abre Docker Desktop, espera a que diga «Engine running», ejecuta «docker compose up -d» y vuelve a lanzar este guion."
}
foreach ($c in "finca-influxdb", "finca-nodered", "finca-grafana") {
    if ((PreguntarDocker inspect -f "{{.State.Running}}" $c) -ne "true") {
        Parar "el contenedor $c no está en marcha. Ejecuta «docker compose up -d» y vuelve a lanzar este guion."
    }
}
$r = Read-Host "Se van a sobrescribir los datos de InfluxDB, Node-RED y Grafana con $Origen. ¿Seguir? (s/N)"
if ($r -ne "s") { Write-Host "Cancelado: no se ha tocado nada."; exit 0 }

# 2. La restauración
Write-Host "· InfluxDB (influx restore --full)"
EjecutarDocker exec finca-influxdb rm -rf /tmp/restaurar
EjecutarDocker cp "$Origen\influxdb" finca-influxdb:/tmp/restaurar
EjecutarDocker exec finca-influxdb influx restore /tmp/restaurar --full -t $token
EjecutarDocker exec finca-influxdb rm -rf /tmp/restaurar
$hecho += "InfluxDB"

Write-Host "· Node-RED"
EjecutarDocker cp "$Origen\nodered\." finca-nodered:/data
# docker cp deja lo copiado a nombre de root, y Node-RED funciona con su propio usuario: sin esto no podría guardar nada.
# Solo /data y lo que trae la copia: /data/datos es la carpeta del CSV, montada de solo lectura, y un chown -R de todo
# /data falla en ella (9-dic-2026).
$partes = @(Get-ChildItem -Force "$Origen\nodered" | ForEach-Object { "/data/" + $_.Name })
EjecutarDocker exec -u 0 finca-nodered chown node-red:node-red /data
if ($partes.Count -gt 0) { EjecutarDocker exec -u 0 finca-nodered chown -R node-red:node-red @partes }
EjecutarDocker compose restart nodered
$hecho += "Node-RED"

Write-Host "· Grafana"
EjecutarDocker compose stop grafana
$grafanaParada = $true
EjecutarDocker cp "$Origen\grafana.db" finca-grafana:/var/lib/grafana/grafana.db
# Lo mismo con Grafana: con grafana.db a nombre de root no arranca («attempt to write a readonly database», 9-dic-2026)
EjecutarDocker compose run --rm --no-deps -T --user 0 --entrypoint chown grafana grafana:root /var/lib/grafana/grafana.db
EjecutarDocker compose start grafana
$grafanaParada = $false
# «Hecho» solo si Grafana se queda en marcha: el 9-dic se reiniciaba en bucle y el guion de entonces dijo «Hecho»
$espera = if ($env:RESTAURAR_ESPERA) { [int]$env:RESTAURAR_ESPERA } else { 15 }
$antes = PreguntarDocker inspect -f "{{.RestartCount}}" finca-grafana
Write-Host "  esperando $espera s a que Grafana se quede en marcha..."
Start-Sleep -Seconds $espera
$estado = PreguntarDocker inspect -f "{{.State.Running}} {{.State.Restarting}} {{.RestartCount}}" finca-grafana
if ("$estado" -ne "true false $antes") {
    Parar "Grafana no se queda en marcha después de restaurar (en marcha, reiniciándose, reinicios: $estado). Mira por qué: docker compose logs --tail 20 grafana"
}
$hecho += "Grafana"

if (Test-Path "$Origen\asistente.jsonl") {
    Copy-Item "$Origen\asistente.jsonl" registro\asistente.jsonl -Force
    $hecho += "registro del asistente"
}
Write-Host ""
Write-Host ("Hecho: restaurado {0} desde {1}." -f ($hecho -join ", "), $Origen) -ForegroundColor Green
Write-Host "Comprueba Grafana (http://localhost:3000) y Node-RED (http://localhost:1880)."
