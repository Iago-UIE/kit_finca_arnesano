# Todas las pruebas automáticas que no necesitan Docker, con una orden (REQ-0031). Windows PowerShell:
#   powershell -ExecutionPolicy Bypass -File scripts\probar.ps1          pruebas básicas
#   powershell -ExecutionPolicy Bypass -File scripts\probar.ps1 -Todo    además la maqueta 3D, su glTF y Grafana
# La cadena en marcha (Docker) se comprueba aparte: docker compose exec gemelo python verificar.py
param([switch]$Todo)
Set-Location (Join-Path $PSScriptRoot "..")
$fallos = 0
function Paso($titulo, [scriptblock]$orden) {
    Write-Host "`n== $titulo"
    & $orden
    if ($LASTEXITCODE -eq 0) { Write-Host "-> bien" } else { Write-Host "-> FALLA"; $script:fallos++ }
}
Paso "Modelos, KPI, escenarios, registro, duplicados, LLM, tabla de decisión, umbral, finca simulada y avisos por correo (PRU-06, 09, 10, 11, 13, 20, 23, 24, 26, 29, 31, 32, 33, 36, 37)" { python -m pytest pruebas -q -p no:cacheprovider }
Paso "Funciones del flujo de Node-RED (PRU-02 a 05, 32 y 35)" { node --test pruebas/flujo.test.js }
Paso "Trazabilidad completa (PRU-20)" { python docs/herramientas/trazabilidad.py --comprobar }
if (Get-Command sh -ErrorAction SilentlyContinue) {
    Paso "Arranque de Node-RED (PRU-14)" { sh pruebas/arranque_nodered.sh }
} else { Write-Host "`n(sin sh: la prueba de arranque de Node-RED se ejecuta en Git Bash o en Linux)" }
if ($Todo) {
    Paso "Consultas Flux de Grafana (PRU-17)" { Push-Location grafana/pruebas; npm install --no-audit --no-fund --silent; node validar_flux.js; $c = $LASTEXITCODE; Pop-Location; $global:LASTEXITCODE = $c }
    Paso "Grabación de agosto con el código del kit (PRU-01)" { node visor/herramientas/grabar.js }
    Paso "Tabla de decisión emulada sobre agosto entero (PRU-30)" { python grafana/pruebas/emular_tabla.py }
    Paso "Finca simulada por el flujo y el servicio del kit (PRU-33)" { node visor/herramientas/grabar.js --simulacion; if ($LASTEXITCODE -eq 0) { python python/evaluar_simulacion.py --comprobar } }
    Paso "Maqueta 3D (PRU-16 y 35)" { Push-Location visor/pruebas; npm install --no-audit --no-fund --silent; npx playwright install chromium; node probar_visor.js --directo; $c = $LASTEXITCODE; Pop-Location; $global:LASTEXITCODE = $c }
    Paso "Maqueta en glTF, válida y con sus tags (PRU-21)" { Push-Location visor/pruebas; node exportar_maqueta.js; $c = $LASTEXITCODE; Pop-Location; $global:LASTEXITCODE = $c }
}
if ($fallos -eq 0) { Write-Host "`nTodas las pruebas pasan." } else { Write-Host "`n$fallos bloques de pruebas fallan." }
exit $fallos
