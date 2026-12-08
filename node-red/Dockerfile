# Node-RED de la finca, listo al arrancar: sin «Manage palette», sin «Import» y sin pegar el token.
# Lo construye docker compose (servicio nodered: build: ./node-red).
# Versión fija (4.1), la misma con la que se ha probado el flujo; «latest» ya es Node-RED 5 y cambia sin avisar.
FROM nodered/node-red:4.1

# 1 · El nodo de InfluxDB, ya instalado en la imagen
RUN npm install --no-audit --no-update-notifier --no-fund node-red-contrib-influxdb@0.7.0

# 2 · El flujo de la finca y el token de InfluxDB. arrancar.sh los copia al volumen /data
#     la primera vez. Si en el volumen está el flujo de una versión anterior del kit sin tocar
#     (huella en flujos_anteriores.json), lo actualiza; si hay un flujo tuyo, no lo pisa.
USER root
COPY flujo_finca_arnesano.json /opt/finca/flows.json
COPY flows_cred.json /opt/finca/flows_cred.json
COPY huella_flujo.js flujos_anteriores.json /opt/finca/
COPY arrancar.sh /opt/finca/arrancar.sh
RUN sed -i 's/\r$//' /opt/finca/arrancar.sh \
 && chmod 755 /opt/finca/arrancar.sh \
 && chmod 644 /opt/finca/flows.json /opt/finca/flows_cred.json /opt/finca/huella_flujo.js /opt/finca/flujos_anteriores.json
USER node-red

ENTRYPOINT ["/opt/finca/arrancar.sh"]
