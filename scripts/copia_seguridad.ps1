# Copia de seguridad del gemelo (REQ-0030), versión para Windows PowerShell. Con los contenedores en marcha.
#   powershell -ExecutionPolicy Bypass -File scripts\copia_seguridad.ps1     → copias\AAAA-MM-DD_HHMM\
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$destino = "copias\" + (Get-Date -Format "yyyy-MM-dd_HHmm")
$token = if ($env:INFLUX_TOKEN) { $env:INFLUX_TOKEN } else { "lab-finca-token-0001" }
New-Item -ItemType Directory -Force -Path $destino | Out-Null
Write-Host "Copia en $destino"
Write-Host "· InfluxDB (influx backup)"
docker exec finca-influxdb rm -rf /tmp/copia
docker exec finca-influxdb influx backup /tmp/copia -t $token
docker cp finca-influxdb:/tmp/copia "$destino\influxdb"
docker exec finca-influxdb rm -rf /tmp/copia
Write-Host "· Node-RED (flujo, credenciales y contexto)"
docker cp finca-nodered:/data "$destino\nodered"
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$destino\nodered\datos", "$destino\nodered\node_modules"
Write-Host "· Grafana (grafana.db)"
docker cp finca-grafana:/var/lib/grafana/grafana.db "$destino\grafana.db"
Write-Host "· Registro del asistente"
if (Test-Path registro\asistente.jsonl) { Copy-Item registro\asistente.jsonl "$destino\asistente.jsonl" } else { Write-Host "  (todavía no hay registro)" }
docker compose images | Out-File -Encoding utf8 "$destino\versiones.txt"
Write-Host "Hecho."
