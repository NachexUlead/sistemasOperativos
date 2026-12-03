#!/usr/bin/env bash
# Uso: source ./cambiar_java.sh 11|17|21
# Ejecutable: ./cambiar_java.sh 17 cambia los enlaces del usuario; source
# actualiza además JAVA_HOME y PATH en la terminal desde la que se invoca.

_lab3_cambiar_java() {
  if [[ $# != 1 || ! $1 =~ ^(11|17|21)$ ]]; then
    echo 'Uso: source ./cambiar_java.sh 11|17|21' >&2
    return 2
  fi
  local version=$1 raiz=${LAB3_JAVA_DIR:-$HOME/.local/share/laboratorioTres}
  local jdk="$raiz/jdks/jdk-$version" n entrada nuevo_path=''
  local -a opciones=(--altdir "$raiz/alternatives" --admindir "$raiz/estado" --log "$raiz/alternatives.log")
  command -v update-alternatives >/dev/null || { echo 'Falta update-alternatives (Ubuntu/WSL).' >&2; return 1; }
  for n in 11 17 21; do
    [[ -x "$raiz/jdks/jdk-$n/bin/java" && -x "$raiz/jdks/jdk-$n/bin/javac" ]] || {
      echo "Falta JDK $n. Ejecuta: python3 instalar_jdks.py" >&2; return 1;
    }
  done
  mkdir -p "$raiz/bin" "$raiz/alternatives" "$raiz/estado" || return 1
  for n in 11 17 21; do
    update-alternatives "${opciones[@]}" --quiet --install "$raiz/bin/java" java \
      "$raiz/jdks/jdk-$n/bin/java" "$n" --slave "$raiz/bin/javac" javac \
      "$raiz/jdks/jdk-$n/bin/javac" || return 1
  done
  update-alternatives "${opciones[@]}" --quiet --set java "$jdk/bin/java" || return 1
  # La ruta directa mantiene cada terminal coherente con su JAVA_HOME,
  # aunque otra terminal cambie los enlaces compartidos de alternatives.
  local -a entradas=()
  IFS=: read -r -a entradas <<< "${PATH-}"
  for entrada in "${entradas[@]}"; do
    case "$entrada" in
      "$raiz/bin"|"$raiz/jdks/jdk-11/bin"|"$raiz/jdks/jdk-17/bin"|"$raiz/jdks/jdk-21/bin") continue ;;
    esac
    nuevo_path+="${nuevo_path:+:}$entrada"
  done
  export JAVA_HOME="$jdk"
  export PATH="$jdk/bin:$raiz/bin${nuevo_path:+:$nuevo_path}"
  hash -r
  printf 'JAVA_HOME=%s\n' "$JAVA_HOME"
  java --version || return 1
  javac --version || return 1
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  _lab3_cambiar_java "$@"
  _lab3_estado=$?
  if (( _lab3_estado == 0 )); then
    echo 'Para actualizar también el entorno de tu terminal: source ./cambiar_java.sh' "$1"
  fi
  exit "$_lab3_estado"
else
  _lab3_cambiar_java "$@"
  return $?
fi
