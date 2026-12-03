#!/usr/bin/env bash
# Uso: bash scripts/vigilar_log.sh [archivo.log] [segundos] [patron ERE]
# Empieza en las líneas nuevas; sigue el nombre tras una rotación.
set -u
if (( $# > 3 )); then
  echo 'Uso: vigilar_log.sh [archivo.log] [segundos] [patron ERE]' >&2
  exit 64
fi
LOG=${1:-app.log}
SEGUNDOS=${2:-30}
PATRON=${3:-ERROR|CRITICAL}
if [[ ! -f "$LOG" || ! -r "$LOG" ]]; then
  printf 'Error: no se puede leer el archivo %s\n' "$LOG" >&2
  exit 1
fi
if [[ ! $SEGUNDOS =~ ^[0-9]+$ ]] || ! awk -v s="$SEGUNDOS" 'BEGIN {exit !(s > 0)}'; then
  echo 'Error: los segundos deben ser un entero positivo.' >&2
  exit 64
fi
grep -E "$PATRON" < /dev/null > /dev/null 2>&1
if (( $? == 2 )); then echo 'Error: expresión regular inválida.' >&2; exit 64; fi
mkdir -p capturas || exit 3
SALIDA=$(mktemp "capturas/captura_$(date '+%Y%m%d_%H%M%S')_XXXXXX.txt") || exit 3
# En WSL, las carpetas /mnt/c pueden no admitir FIFO. El temporal del
# sistema usa el filesystem Linux y la captura final queda en capturas/.
TEMPORAL=$(mktemp -d "${TMPDIR:-/tmp}/centinela_XXXXXX") || exit 3
mkfifo "$TEMPORAL/entrada" "$TEMPORAL/filtrado" || { rm -rf "$TEMPORAL"; exit 3; }
TAIL_PID=''; GREP_PID=''; TEE_PID=''; SLEEP_PID=''
limpiar() {
  trap '' INT TERM
  if [[ -n $SLEEP_PID ]]; then kill "$SLEEP_PID" 2>/dev/null || true; wait "$SLEEP_PID" 2>/dev/null || true; fi
  if [[ -n $TAIL_PID ]]; then kill "$TAIL_PID" 2>/dev/null || true; wait "$TAIL_PID" 2>/dev/null || true; fi
  # Al cerrar tail, grep y tee reciben EOF; se conserva su salida pendiente.
  if [[ -n $GREP_PID ]]; then wait "$GREP_PID" 2>/dev/null || true; fi
  if [[ -n $TEE_PID ]]; then wait "$TEE_PID" 2>/dev/null || true; fi
  rm -rf "$TEMPORAL"
}
trap limpiar EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
grep --line-buffered -E "$PATRON" < "$TEMPORAL/entrada" > "$TEMPORAL/filtrado" &
GREP_PID=$!
tee "$SALIDA" < "$TEMPORAL/filtrado" &
TEE_PID=$!
tail -n 0 -F "$LOG" > "$TEMPORAL/entrada" 2> "$TEMPORAL/tail.stderr" &
TAIL_PID=$!
printf 'CENTINELA DE LOGS | %ss | patrón: %s\n' "$SEGUNDOS" "$PATRON"
sleep "$SEGUNDOS" &
SLEEP_PID=$!
wait "$SLEEP_PID"
SLEEP_PID=''
limpiar
trap - EXIT
printf 'Captura guardada en: %s\n' "$SALIDA"
printf 'Líneas capturadas: %s\n' "$(wc -l < "$SALIDA")"
