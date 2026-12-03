# Laboratorio 3 — Cambio de versión de Java

La solución para **Ubuntu/WSL** está en `cambiar_java.sh`. El informe explica la instalación, `chmod`, `nano`, los parámetros, `update-alternatives`, `JAVA_HOME`, `PATH`, `export` y `source`, e incorpora las capturas reales de las pruebas.

## Empezar

En una terminal Bash de WSL, entra en esta carpeta y ejecuta:

```bash
python3 instalar_jdks.py
chmod u+x cambiar_java.sh verificar.sh
source ./cambiar_java.sh 17
```

En este equipo ya se instalaron los tres JDK bajo `~/.local/share/laboratorioTres/jdks/`. El instalador detecta sus instalaciones anteriores. En otro equipo necesita Linux, Python 3.12 o superior, Internet y `update-alternatives` (incluido en Ubuntu).

## Cambiar la versión activa

```bash
source ./cambiar_java.sh 11
source ./cambiar_java.sh 17
source ./cambiar_java.sh 21
java --version
javac --version
echo "$JAVA_HOME"
```

Usa `source` para actualizar el entorno de **esa terminal**. Ejecutar `./cambiar_java.sh 17` también funciona, pero las variables que exporta pertenecen al proceso hijo: no cambian el `JAVA_HOME` de la terminal que lo llamó. Los enlaces privados de alternatives sí son archivos persistentes. El script antepone la ruta directa del JDK para mantener cada terminal coordinada con su propio `JAVA_HOME`.

La selección no modifica `/usr/bin`, `/etc/alternatives` ni los archivos de inicio de Bash. Al abrir una terminal nueva, vuelve a usar `source` con la versión deseada. El script y las pruebas corresponden a WSL/Ubuntu; no se ha probado macOS.

## Verificar

```bash
bash verificar.sh
```

Compila y ejecuta `ejemplo/HolaVersion.java` con los tres JDK, comprueba las rutas de Java y del compilador, rechaza parámetros inválidos y verifica que los cambios repetidos no dupliquen las rutas del laboratorio en `PATH`.

## Archivos de entrega

- `cambiar_java.sh`: selector de versión, de 55 líneas.
- `instalar_jdks.py`: instalación reproducible desde Adoptium con validación SHA-256.
- `verificar.sh`: prueba de integración con los JDK reales.
- `ejemplo/HolaVersion.java`: programa usado para comprobar compilación, ejecución y herencia de `JAVA_HOME`.
- `INFORME.pdf`, `INFORME.docx` e `INFORME.md`: explicación y evidencias.
- `evidencias/`: diez capturas PNG, sus pantallas de texto, la sesión original de terminal, resultados de pruebas y datos de instalación.
- `evidencias/indice.html`: índice para abrir las capturas cómodamente.
- `material_original/`: guía del laboratorio y extracción de su texto.
- `entrega_laboratorio_tres.zip`: paquete completo, sin incluir los JDK descargados.

Las capturas se tomaron de una sesión Bash real mediante un emulador de terminal en un navegador local conectado a un pseudoterminal de Ubuntu/WSL. No son imágenes construidas a partir de resultados inventados. Las pruebas se realizaron en una carpeta temporal del filesystem Linux para poder demostrar el cambio de permisos; la entrega se copia después a la carpeta del repositorio en Windows.

En `/mnt/c`, el manejo de permisos depende de la configuración de DrvFS. Si necesitas comprobar visualmente el cambio de `chmod`, copia la carpeta a tu directorio Linux, por ejemplo `~/laboratorioTres`, y repite los comandos allí.
