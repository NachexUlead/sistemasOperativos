#!/usr/bin/env bash
# Prueba de integración: versiones reales, compilación y parámetros.
set -eu
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
TEMPORAL=$(mktemp -d)
trap 'rm -rf "$TEMPORAL"' EXIT
for v in 11 17 21; do
  source ./cambiar_java.sh "$v"
  [[ $(java --version | head -n 1) == "openjdk $v."* ]]
  [[ $(javac --version) == "javac $v."* ]]
  [[ $(readlink -f "$(command -v java)") == "$JAVA_HOME/bin/java" ]]
  [[ $(readlink -f "$(command -v javac)") == "$JAVA_HOME/bin/javac" ]]
  mkdir "$TEMPORAL/$v"
  javac -d "$TEMPORAL/$v" ejemplo/HolaVersion.java
  java -cp "$TEMPORAL/$v" HolaVersion
  echo "OK: selección, compilación y ejecución con Java $v"
done
ANTERIOR_JAVA_HOME=$JAVA_HOME
ANTERIOR_PATH=$PATH
for argumento in 99 texto ''; do
  if source ./cambiar_java.sh "$argumento"; then
    echo 'ERROR: se aceptó un argumento inválido' >&2; exit 1
  else
    [[ $? == 2 ]]
  fi
  [[ $JAVA_HOME == "$ANTERIOR_JAVA_HOME" && $PATH == "$ANTERIOR_PATH" ]]
done
if source ./cambiar_java.sh; then exit 1; else [[ $? == 2 ]]; fi
if source ./cambiar_java.sh 11 17; then exit 1; else [[ $? == 2 ]]; fi
echo 'OK: argumentos inválidos rechazados sin alterar el entorno'
source ./cambiar_java.sh 17
source ./cambiar_java.sh 17
BASE=${LAB3_JAVA_DIR:-$HOME/.local/share/laboratorioTres}
[[ $(tr ':' '\n' <<< "$PATH" | grep -Fxc "$BASE/jdks/jdk-17/bin") == 1 ]]
[[ $(tr ':' '\n' <<< "$PATH" | grep -Fxc "$BASE/bin") == 1 ]]
echo 'OK: los cambios repetidos no duplican rutas en PATH'
echo 'TODAS LAS PRUEBAS PASARON'
