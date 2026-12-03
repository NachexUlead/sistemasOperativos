#!/usr/bin/env bash
# Uso: bash scripts/reporte_log.sh [--web] [archivo.log] [umbral_errores]
# Ejecutar desde la carpeta donde se quieren guardar los reportes.
set -u
export LC_ALL=C
WEB=0
if [[ ${1:-} == --web ]]; then WEB=1; shift; fi
if (( $# > 2 )); then
  echo 'Uso: reporte_log.sh [--web] [archivo.log] [umbral_errores]' >&2
  exit 64
fi
LOG=${1:-app.log}
UMBRAL=${2:-20}
if [[ ! -f "$LOG" || ! -r "$LOG" ]]; then
  printf 'Error: no se puede leer el archivo %s\n' "$LOG" >&2
  exit 1
fi
if [[ ! $UMBRAL =~ ^[0-9]+$ ]]; then
  echo 'Error: el umbral debe ser un entero mayor o igual a cero.' >&2
  exit 64
fi
mkdir -p reportes || exit 3
REPORTE=$(mktemp "reportes/reporte_$(date '+%Y%m%d_%H%M%S')_XXXXXX.txt") || exit 3
if (( WEB )); then
  ERRORES=$(awk '$9 ~ /^5[0-9][0-9]$/ {n++} END {print n+0}' "$LOG")
else
  ERRORES=$(grep -cE '\[(ERROR|CRITICAL)\]' "$LOG" || true)
fi
{
  echo 'CENTINELA DE LOGS | observar, contar, explicar'
  printf '===== REPORTE DE %s =====\n' "$LOG"
  printf 'Generado: %s\n' "$(date '+%Y-%m-%d %H:%M:%S %Z')"
  printf 'Líneas totales: %s\n' "$(awk 'END {print NR+0}' "$LOG")"
  printf 'Umbral: %s\nEventos de alerta: %s\n' "$UMBRAL" "$ERRORES"
  if (( WEB )); then
    echo 'Códigos HTTP (cantidad / código):'
    awk 'NF >= 9 {print $9}' "$LOG" | sort | uniq -c | sort -k1,1nr -k2,2
    echo 'Top 5 IPs con respuestas 5xx:'
    awk '$9 ~ /^5[0-9][0-9]$/ {print $1}' "$LOG" | sort | uniq -c | sort -k1,1nr -k2,2 | head -n 5
  else
    echo 'Conteo por nivel:'
    for n in DEBUG INFO WARN ERROR CRITICAL; do
      printf '%s: %s\n' "$n" "$(grep -c "\[$n\]" "$LOG" || true)"
    done
    echo 'Top 5 servicios con ERROR o CRITICAL (cantidad / servicio):'
    awk '$3 ~ /^\[(ERROR|CRITICAL)\]$/ {split($4,s,"["); print s[1]}' "$LOG" |
      sort | uniq -c | sort -k1,1nr -k2,2 | head -n 5
    echo 'Ranking de IPs con login fallido (cantidad / IP):'
    { grep 'Login fallido' "$LOG" || true; } |
      { grep -oE '[0-9]+(\.[0-9]+){3}' || true; } |
      sort | uniq -c | sort -k1,1nr -k2,2
    echo 'Últimos 5 eventos CRITICAL:'
    { grep '\[CRITICAL\]' "$LOG" || true; } | tail -n 5
  fi
} > "$REPORTE"
if (( $? != 0 )); then echo 'Error al escribir el reporte.' >&2; exit 3; fi
printf 'Reporte guardado en: %s\n' "$REPORTE"
if awk -v e="$ERRORES" -v u="$UMBRAL" 'BEGIN {exit !(e >= u)}'; then
  printf 'ALERTA: %s eventos; umbral %s.\n' "$ERRORES" "$UMBRAL"
  exit 2
fi
printf 'OK: %s eventos; umbral %s.\n' "$ERRORES" "$UMBRAL"
exit 0
