#!/bin/bash
set -e

DATA_DIR="${DATA_DIR:-/app/DataBase/data/raw}"

download_data() {
    # Si DATA_DIR apunta a un Volume y esta vacio, descargar datos de BrainWeb
    if [ -d "$(dirname "$DATA_DIR")" ]; then
        FILE_COUNT=$(find "$DATA_DIR" -name '*.mnc.gz' 2>/dev/null | wc -l)

        if [ "$FILE_COUNT" -lt 108 ]; then
            echo "=== Datos MRI no encontrados ($FILE_COUNT/108). Descargando de BrainWeb en background... ==="
            mkdir -p "$DATA_DIR"

            # Crear directorio padre y symlink para que download_sbd.py escriba en el Volume
            mkdir -p /app/DataBase/data
            rm -rf /app/DataBase/data/raw
            ln -sfn "$DATA_DIR" /app/DataBase/data/raw

            cd /app/DataBase

            # Descargar sujetos "normal" (54 volumenes)
            python -c "
import json
with open('config/download_config.json') as f:
    c = json.load(f)
c['subject'] = 'normal'
with open('config/download_config.json', 'w') as f:
    json.dump(c, f, indent=2)
"
            echo "=== Descargando sujetos NORMAL... ==="
            python scripts/download_sbd.py || echo "WARN: Errores en descarga normal"

            # Descargar sujetos "ms" (54 volumenes)
            python -c "
import json
with open('config/download_config.json') as f:
    c = json.load(f)
c['subject'] = 'ms'
with open('config/download_config.json', 'w') as f:
    json.dump(c, f, indent=2)
"
            echo "=== Descargando sujetos MS... ==="
            python scripts/download_sbd.py || echo "WARN: Errores en descarga ms"

            FINAL_COUNT=$(find "$DATA_DIR" -name '*.mnc.gz' 2>/dev/null | wc -l)
            echo "=== Descarga completada: $FINAL_COUNT archivos ==="
        else
            echo "=== Datos MRI encontrados ($FILE_COUNT archivos). Saltando descarga. ==="
        fi
    fi
}

# Lanzar descarga en background para no bloquear el healthcheck
download_data &

# Iniciar gunicorn (arranca inmediato, healthcheck pasa mientras los datos se descargan)
exec gunicorn --config /app/DataBase/api/gunicorn.conf.py --chdir /app/DataBase/api app:app
