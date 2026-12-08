# Restaura una copia hecha con scripts\copia_seguridad.ps1 (REQ-0030). Sobrescribe los datos actuales.
#   powershell -ExecutionPolicy Bypass -File scripts\restaurar.ps1 copias\AAAA-MM-DD_HHMM
param([Parameter(Mandatory = $true)][string]$Origen)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$token = if ($env:INFLUX_TOKEN) { $env:INFLUX_TOKEN } else { "lab-finca-token-0001" }
if (-not (Test-Path "$Origen\influxdb")) { throw "No encuentro $Origen\influxdb" }
$r = Read-Host "Se van a sobrescribir los datos de InfluxDB, Node-RED y Grafana con $Origen. ¿Seguir? (s/N)"
if ($r -ne "s") { Write-Host "Cancelado"; exit 0 }
Write-Host "· InfluxDB (influx restore --full)"
docker exec finca-influxdb rm -rf /tmp/restaurar
docker cp "$Origen\influxdb" finca-influxdb:/tmp/restaurar
docker exec finca-influxdb influx restore /tmp/restaurar --full -t $token
docker exec finca-influxdb rm -rf /tmp/restaurar
Write-Host "· Node-RED"
docker cp "$Origen\nodered\." finca-nodered:/data
docker compose restart nodered
Write-Host "· Grafana"
docker compose stop grafana
docker cp "$Origen\grafana.db" finca-grafana:/var/lib/grafana/grafana.db
docker compose start grafana
if (Test-Path "$Origen\asistente.jsonl") { Copy-Item "$Origen\asistente.jsonl" registro\asistente.jsonl -Force }
Write-Host "Hecho. Comprueba Grafana (http://localhost:3000) y Node-RED (http://localhost:1880)."
