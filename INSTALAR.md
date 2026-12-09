# Gemelo digital del riego · guía de instalación y arranque

Finca de Arnesano (Italia) · kit 7.2 · Iago Casalderrey Casalderrey · Empresa Inteligente y Gemelos Digitales (UIE) ·
9 de diciembre de 2026

## Resumen

Esta guía explica qué hay en el paquete `kit_finca_arnesano_v7_2.zip`, qué hace falta instalar y cómo poner en
marcha el gemelo digital del riego, comprobarlo y pararlo. Todo funciona en seis contenedores de Docker, así que
solo hay que instalar Docker. El porqué de cada pieza está en la documentación técnica (`docs/`) y la referencia
completa, en `README.md`.

**En resumen:** `docker compose up -d --build`, `docker compose exec gemelo python verificar.py` y, en el
navegador, <http://localhost:1880> → pestaña 1 → **▶ Demo: agosto**.

**Qué está comprobado.** Con Docker Desktop en Windows. En el PC del autor, la versión 6 el 3-dic-2026
(`verificar.py`, 53 de 53) y la 7 el 6-dic-2026 (`verificar.py --simulacion`, 61 de 61). En el portátil de la
exposición, la 7.2 el 8-dic-2026: `verificar.py --con-fallo`, 64 de 64, un correo de aviso real y una copia de
seguridad; el 9-dic, `verificar.py --simulacion` (65 de 65) y una copia restaurada después de borrar el volumen de
InfluxDB. Las salidas están en `docs/evidencias/`. **Sin probar:** macOS o Linux (las órdenes son las mismas).

**Sin Docker** se puede ver igualmente la maqueta 3D, que trae grabados agosto y la finca simulada (apartado 6.5).

## 1. Qué hay en el paquete

*Tabla 1. Contenido del paquete.*

| Fichero o carpeta | Para qué sirve |
|---|---|
| `INSTALAR.md` · `INSTALAR.pdf` | Esta guía, en texto y en PDF |
| `documentos_rubrica/` | Un documento de una página por criterio de la rúbrica, en su orden, y la documentación completa en PDF |
| `README.md` | La referencia completa: cada pieza, los temas MQTT, las alertas, los paneles y los problemas conocidos |
| `docker-compose.yml` | Levanta los seis contenedores con una orden |
| `mosquitto.conf` | La configuración del broker MQTT |
| `node-red/` | El flujo de Node-RED (5 pestañas): reproduce los sensores, valida y clasifica los datos, lanza las alertas y sirve el asistente. Se carga solo al arrancar |
| `python/` | El gemelo (modelos, previsiones, KPI, detectores y asistente), el servicio de avisos por correo y `verificar.py`, que comprueba la cadena entera |
| `grafana/` | La fuente de datos y los dos paneles, que se cargan solos |
| `visor/gemelo_3d.html` | La maqueta 3D, en un solo fichero que se abre con el navegador |
| `datos/` | El registro de la finca (33 259 filas, de febrero a septiembre de 2025) y la finca simulada, que no son datos de la finca |
| `scripts/` | Pruebas con una orden, copia de seguridad y restauración, para Windows y para Linux o macOS |
| `pruebas/` | Las pruebas automáticas |
| `docs/` | La documentación técnica |
| `capturas/` | Capturas de pantalla de los ensayos |
| `.env.ejemplo` | Plantilla de la cuenta de correo para los avisos. Es opcional |

Al usarlo aparecen además `registro/` (lo que guardan `verificar.py` y el asistente) y, si se hace una copia de
seguridad, `copias/`.

## 2. Qué hace falta

*Tabla 2. Programas y requisitos.*

| Qué | Versión | Para qué |
|---|---|---|
| Docker Desktop (Windows 10 u 11, o macOS) o Docker Engine con Compose v2 (Linux) | La actual. Comprobado con Docker Desktop en Windows | Ejecuta los seis contenedores |
| Un navegador | Chrome, Edge o Firefox | Node-RED, Grafana, el asistente y la maqueta 3D |
| Memoria | 4 GB libres | — |
| Conexión a Internet | Solo la primera vez | Descargar las imágenes de Docker |

*Tabla 3. Puertos que tienen que estar libres.*

| Puerto | Pieza | Qué hay ahí |
|---|---|---|
| 1880 | Node-RED | El flujo, los botones de la demo y el asistente (`/asistente`) |
| 1883 | Mosquitto | El broker MQTT |
| 9001 | Mosquitto | MQTT para el navegador: la maqueta en directo |
| 3000 | Grafana | Los paneles |
| 8086 | InfluxDB | La base de datos |
| 8090 | Avisos por correo | Su página, solo desde el propio ordenador |

Si otro proyecto de Docker usa esos puertos (por ejemplo, el laboratorio de Helsinki), hay que pararlo antes con
`docker compose down` en su carpeta.

## 3. Instalación

**Docker.** En Windows 10 u 11, instala Docker Desktop desde la web de Docker (docker.com). Funciona sobre WSL 2:
si el instalador pide activarlo, acepta y reinicia. Después abre Docker Desktop y espera a que diga que está en
marcha. En macOS es el mismo programa; en Linux, Docker Engine y el complemento Compose v2 desde el gestor de
paquetes (estos dos casos, sin probar). Para comprobarlo: `docker compose version` tiene que responder con una
versión 2.

**El proyecto.** Descárgalo del repositorio, <https://github.com/Iago-UIE/kit_finca_arnesano>: con `git clone https://github.com/Iago-UIE/kit_finca_arnesano.git` o con
el botón «Code» → «Download ZIP». También vale el zip de la entrega, `kit_finca_arnesano_v7_2.zip`, descomprimido.
Después abre un terminal dentro de la carpeta. En Windows: clic derecho en la carpeta → «Abrir en Terminal», o abre
PowerShell y entra con `cd`.

## 4. Arranque

```
docker compose up -d --build
docker compose ps
```

La primera vez descarga y construye las imágenes, y tarda unos minutos; las siguientes, segundos.
`docker compose ps` tiene que enseñar los seis contenedores en marcha:

*Tabla 4. Los seis contenedores.*

| Contenedor | Qué es |
|---|---|
| `finca-mosquitto` | El broker MQTT |
| `finca-nodered` | Node-RED con el flujo de la finca |
| `finca-influxdb` | La base de datos de series temporales |
| `finca-grafana` | Los paneles |
| `finca-gemelo` | El gemelo en Python: modelos, previsiones, KPI, detectores y asistente |
| `finca-avisos` | Los avisos por correo de las averías |

Para ver que han arrancado bien: `docker compose logs gemelo` dice «Conectado al broker» y
`docker compose logs nodered` dice «[finca] Flujo de la finca cargado».

## 5. Comprobación

```
docker compose exec gemelo python verificar.py
```

Tarda unos 30 segundos. Repasa la cadena entera: el broker, los sensores, la sombra digital, el gemelo, las
órdenes, el asistente, los avisos, InfluxDB, las consultas de Grafana, la tabla «Qué hacer», de dónde salen los
datos y el servicio de correo. Escribe una lista de ✔ y ✘ y la guarda en `registro/verificacion_FECHA.txt`. Si no
llegaban datos, arranca la demo de agosto. **No es la demo**: termina sola.

*Tabla 5. Variantes de la comprobación.*

| Orden | Qué añade | Comprobaciones |
|---|---|---|
| `verificar.py` | — | 61 |
| `verificar.py --con-fallo` | Provoca una caída de la red y comprueba que se avise | 64 |
| `verificar.py --simulacion` | Arranca la finca simulada con agosto en marcha y comprueba que no se mezclan | 65 |

## 6. Primeros pasos: la demo

### 6.1 El registro real

En Node-RED (<http://localhost:1880>), pestaña «1 · Reproductor (el Excel)», pulsa el cuadradito de
**▶ Demo: agosto**. Reproduce el registro real del 25 de julio al 1 de septiembre de 2025: diez minutos de finca
cada 0,2 segundos, unos 18 minutos en total. Lo que se ve:

- A los pocos segundos salta «Sonda caída» en el sector 3: su sonda marca 0 % desde julio.
- Hacia los 15 segundos la humedad deja de moverse y salta «Red caída». Es un corte real del registro y vuelve
  solo hacia los 25 segundos.
- El tomate en suelo no se riega en todo el mes y el arándano pasa más de la mitad del tiempo en estrés. Es lo
  que pasó en la finca, y es lo que el gemelo detecta.

### 6.2 Dónde mirarlo

*Tabla 6. Pantallas del gemelo.*

| Qué | Dónde | Usuario y contraseña |
|---|---|---|
| Maqueta 3D | `visor/gemelo_3d.html` con doble clic → **En directo** | — |
| Vista para quien decide | <http://localhost:3000> → *Dashboards* → *Finca Arnesano* → «Finca de Arnesano · vista para quien decide» | `lab` · `lab-finca-2026` |
| Panel técnico | El mismo sitio → «Gemelo del riego · finca de Arnesano» | `lab` · `lab-finca-2026` |
| Asistente | <http://localhost:1880/asistente>, por ejemplo: «¿cuándo tengo que regar el arándano?» | — |
| Avisos por correo | <http://localhost:8090> | — |
| Base de datos | <http://localhost:8086> → *Data Explorer* → bucket `finca` | `lab` · `lab-finca-2026` |

Abre la maqueta en directo antes de pulsar ▶: los avisos no se guardan, y los que saltaron antes de conectarla no
se ven. Los paneles de Grafana enseñan la última media hora o la última hora: si dicen «No data», pulsa otra vez
▶ y míralos mientras corre.

### 6.3 La finca simulada

**▶ Demo: riego automático (simulación)**, en la misma pestaña. Es una finca simulada, no la real: el mismo
tiempo de agosto, un suelo simulado y un controlador que riega cada sector al entrar en estrés. Todas las
pantallas dicen «Simulación». No hace falta pulsar ⏹ Parar: cada ▶ para la demo que estuviera en marcha.

### 6.4 Un fallo provocado

```
docker compose stop gemelo
docker compose start gemelo
```

Con la primera orden, la maqueta dice «Gemelo caído» en menos de un segundo y el servicio de avisos manda el
correo «Gemelo caído», si hay cuenta configurada. Con la segunda, el gemelo vuelve. La pestaña 1 de Node-RED
tiene además botones ⚡ para provocar otros fallos; el guion está en `docs/07_despliegue.md`, apartado 7.8.

### 6.5 Sin Docker

Abre `visor/gemelo_3d.html` con doble clic, elige «Grabación de agosto» o «Simulación con riego» y pulsa ▶ (o la
barra espaciadora). Va grabado: no necesita nada más que el navegador.

## 7. Parada

*Tabla 7. Cómo pararlo.*

| Qué | Orden |
|---|---|
| Parar sin borrar nada | `docker compose stop` (se reanuda con `docker compose start`) |
| Parar y quitar los contenedores, conservando los datos | `docker compose down` (se vuelve con `docker compose up -d`) |
| **No usar** | `docker compose down -v`: borra los volúmenes con los datos de InfluxDB, Node-RED y Grafana |

## 8. Opciones y ajustes

- **Avisos por correo de verdad.** Copia `.env.ejemplo` como `.env` y pon una cuenta de Gmail con la verificación
  en dos pasos activada y una contraseña de aplicación (nunca la contraseña normal). Después,
  `docker compose up -d` y, en <http://localhost:8090>, «Mandar un correo de prueba». Sin cuenta, la página
  enseña cada correo con «No ha salido: el correo no está configurado» y todo lo demás funciona igual.
- **Velocidad y fechas de la demo.** Doble clic en el botón ▶ de Node-RED y cambia `ms_por_fila`, `desde` y
  `hasta`. **▶ Temporada completa** reproduce del 9 de febrero al 27 de septiembre de 2025 (unos 55 minutos).
- **Copia de seguridad y restauración.** En Windows,
  `powershell -ExecutionPolicy Bypass -File scripts\copia_seguridad.ps1` deja la copia en `copias\FECHA` y
  termina con la orden exacta para restaurarla (cópiala tal cual). La restauración pide confirmación porque
  sobrescribe los datos. En Linux o
  macOS, `sh scripts/copia_seguridad.sh` y `sh scripts/restaurar.sh`. La copia termina con «Hecho: copia completa»
  y los megas de cada parte; si Docker no está en marcha, lo dice y no copia nada. Copia y restauración probadas en el
  portátil de la exposición el 9-dic (`docs/07_despliegue.md`, apartado 7.5). Primero la copia, después lo demás.
- **Pruebas automáticas, sin Docker.** Necesitan Python 3.11 o posterior y Node 18 o posterior. En Windows,
  `powershell -ExecutionPolicy Bypass -File scripts\probar.ps1`; en Linux o macOS, `sh scripts/probar.sh`.

## 9. Si algo falla

*Tabla 8. Problemas frecuentes.*

| Qué pasa | Por qué | Qué hacer |
|---|---|---|
| Cualquier orden de `docker` dice `error during connect` y acaba en `dockerDesktopLinuxEngine: The system cannot find the file specified` | Docker Desktop no está abierto, o todavía está arrancando | Abrir Docker Desktop y esperar a que diga *Engine running*; después, `docker compose up -d` y repetir la orden. Lo que se lanzó mientras tanto no ha hecho nada (pasó el 8-dic con una copia de seguridad: `docs/08_verificacion.md`, §8.4.8) |
| `docker compose up` dice que un puerto está ocupado | Otro programa o proyecto usa ese puerto, por ejemplo el laboratorio de Helsinki | `docker compose down` en la carpeta del otro proyecto y volver a `docker compose up -d` |
| Node-RED sale vacío | El volumen de Node-RED ya tenía un flujo | Menú ☰ → *Import* → `node-red/flujo_finca_arnesano.json` → *Import* → **Deploy**. O empezar Node-RED de cero: `docker compose rm -sf nodered`, `docker volume rm kit-finca_nodered_data` y `docker compose up -d` |
| No se mueve nada | La demo no está en marcha: dura 18 minutos y no vuelve a empezar sola | Pulsar otra vez **▶ Demo: agosto** |
| Grafana dice «No data» | Los paneles enseñan la última media hora o la última hora | Pulsar ▶ y mirarlos mientras corre |
| La maqueta no se conecta en directo | El broker no está en marcha o el puerto 9001 está ocupado | `docker compose ps`: `finca-mosquitto` tiene que estar en marcha |
| El correo de prueba no sale | La cuenta no vale o la red bloquea el correo saliente | La página dice el motivo. Hace falta una contraseña de aplicación; en redes que bloquean el correo, los datos del móvil |
| `verificar.py` dice que el flujo es antiguo | Ese ordenador ya tenía un kit anterior a la 6, o un flujo cambiado a mano, y Node-RED no lo pisa (pasó en el portátil del autor el 8-dic) | Empezar Node-RED de cero, como en la segunda fila, con `docker compose up -d --build` |
| http://localhost:3000 rechaza la conexión y `docker compose ps grafana` dice `Restarting` | Mira `docker compose logs --tail 20 grafana`. Con «attempt to write a readonly database», su base de datos quedó a nombre de root: pasó el 9-dic al restaurar una copia con el guion de antes | Una orden cada vez: `docker compose stop grafana`, `docker compose run --rm --no-deps -T --user 0 --entrypoint chown grafana grafana:root /var/lib/grafana/grafana.db` y `docker compose start grafana`. Si el log dice que la base de datos es de una versión más nueva, pon esa versión de Grafana en `docker-compose.yml` |
| El correo sale «sin configurar» aunque pusiste la cuenta | Docker lee el `.env` de la carpeta desde la que se lanza, y está en otra (por ejemplo, la de una versión anterior) | Copiar el `.env` a la carpeta desde la que se lanza y `docker compose up -d` |

Más casos, y cómo actualizar desde una versión anterior del kit, en `README.md` («Puesta en marcha»).
