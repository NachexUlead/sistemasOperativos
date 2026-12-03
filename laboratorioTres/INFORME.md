# Laboratorio 3: Cambio de configuración de ejecución

Sistemas Operativos. Universidad LEAD. III cuatrimestre de 2026.

## 1. Objetivo y entorno utilizado

Se preparó una solución para Ubuntu 24.04 sobre Windows Subsystem for Linux (WSL). Se instalaron tres JDK y se creó un script Bash para seleccionar la versión, ejecutar Java y compilar con el javac correspondiente. Se eligió la rama de Windows/WSL de la guía.

Las versiones instaladas y comprobadas fueron 11 (11.0.33+10), 17 (17.0.21+9), 21 (21.0.13+9). Se utilizó Eclipse Temurin, una distribución de OpenJDK. Se instaló el JDK completo porque el laboratorio incluye preparar y compilar programas: java ejecuta el programa y javac lo compila.

## 2. Instalación de las tres versiones

El archivo instalar_jdks.py consulta la API de Adoptium, descarga el archivo comprimido correspondiente a cada versión y arquitectura, verifica su suma SHA-256 y lo extrae en la carpeta personal del usuario. La instalación se ejecuta con:

```bash
python3 instalar_jdks.py
```

Las tres carpetas quedan bajo ~/.local/share/laboratorioTres/jdks/, con los nombres jdk-11, jdk-17 y jdk-21. Los archivos se instalan en Linux, no como aplicaciones de Windows. La instalación no requiere sudo ni reemplazar una instalación del sistema. En este equipo ya se completó y se guardaron las direcciones de descarga, versiones y sumas de verificación en evidencias/instalacion.json.

Para comprobar una instalación específica sin depender de PATH se puede ejecutar su archivo java directamente:

```bash
B="$HOME/.local/share/laboratorioTres"
"$B/jdks/jdk-11/bin/java" --version
"$B/jdks/jdk-17/bin/java" --version
"$B/jdks/jdk-21/bin/java" --version
```

La captura 01 muestra las tres versiones instaladas y sus compiladores. Se eligieron 11, 17 y 21, por lo que java --version es válido para las tres. Si se escogiera Java 8, debe utilizarse java -version, porque esa versión no reconoce la forma larga --version.

## 3. Cómo funciona el script y cómo recibe parámetros

El script principal es cambiar_java.sh. Recibe exactamente un parámetro: 11, 17 o 21. Bash entrega los argumentos mediante parámetros posicionales: $1 contiene el primero y $# indica cuántos se recibieron. Las comillas en "$1" evitan separar el argumento en palabras. Una versión diferente, la ausencia del parámetro o recibir más de uno devuelve el código 2 y muestra el uso correcto.

```bash
source ./cambiar_java.sh 11
source ./cambiar_java.sh 17
source ./cambiar_java.sh 21
```

El script verifica que estén presentes los tres JDK, registra las alternativas privadas, selecciona el ejecutable pedido y actualiza JAVA_HOME y PATH. Ejecuta hash -r para limpiar la caché de comandos de Bash y muestra las versiones de java y javac. Los retornos son 0 si funciona, 2 si los parámetros son inválidos y 1 si falta una dependencia o falla la configuración.

Se usa source para ejecutar las instrucciones dentro de la terminal actual. Si se ejecuta ./cambiar_java.sh 17, el archivo corre en un proceso hijo: puede cambiar los enlaces de alternatives, pero no puede modificar las variables de entorno del proceso padre. La captura 09 demuestra esa diferencia. Los errores del script no cierran la terminal desde la cual se carga con source.

## 4. Permisos: qué hace chmod y cómo se hizo ejecutable

chmod cambia los permisos de un archivo. Los permisos básicos son r para lectura, w para escritura y x para ejecución. Se asignan al propietario (u), al grupo (g) y a otros usuarios (o). En chmod u+x, u identifica al propietario, + agrega un permiso y x es ejecución; los demás permisos se conservan.

En la carpeta de pruebas se ejecutaron estos comandos:

```bash
chmod u-x cambiar_java.sh
ls -l cambiar_java.sh
chmod u+x cambiar_java.sh
ls -l cambiar_java.sh
./cambiar_java.sh 11
```

Antes del cambio se observó -rw-r--r-- y después -rwxr--r--: apareció la x del propietario. Esto corresponde al cambio de 644 a 744 en esa copia. El archivo empieza con #!/usr/bin/env bash, que indica qué intérprete usar al ejecutarlo directamente. La captura 03 muestra el cambio de permisos y la ejecución correcta con el parámetro 11.

Para ./cambiar_java.sh se necesita permiso de ejecución. Para source ./cambiar_java.sh basta poder leerlo, porque source carga sus instrucciones en Bash. Se hizo ejecutable para cumplir el ejercicio y poder usar también su ejecución directa.

La prueba de permisos se realizó en una carpeta del filesystem Linux. En carpetas de Windows montadas bajo /mnt/c, lo que muestra chmod depende de la configuración de DrvFS. Si no se aprecia el cambio, puede copiarse el trabajo a ~/laboratorioTres y repetirlo allí.

## 5. Uso de nano

Se abrió el archivo con nano, un editor de texto de terminal:

```bash
nano cambiar_java.sh
```

Para editar se escribe o se mueve el cursor con las flechas. Ctrl+O guarda el archivo, Enter confirma el nombre y Ctrl+X sale. Se abrió el script, se guardó y se cerró con esa secuencia. La captura 02 corresponde al editor real mostrando su contenido. En este Ubuntu, pico también está disponible, pero se utilizó nano.

## 6. Para qué sirve update-alternatives

update-alternatives administra grupos de enlaces simbólicos para escoger qué implementación corresponde a un nombre de comando. --install registra una opción y su prioridad; --set realiza una selección explícita; --display muestra el grupo y --config ofrece una selección interactiva. En modo automático influye la prioridad; al elegir con --set, la selección pasa a modo manual.

Normalmente Ubuntu administra enlaces en /etc/alternatives y una base de datos en /var/lib/dpkg/alternatives. En esta solución se usan --altdir y --admindir para crear un grupo privado en ~/.local/share/laboratorioTres. Así se demuestra el mecanismo real sin modificar /usr/bin ni requerir privilegios administrativos.

Java es el enlace principal y javac se registró mediante --slave. Por ello, al seleccionar Java 17, el enlace privado del compilador también apunta a javac de Java 17. El registro de una versión tiene esta forma; el script la repite para 11, 17 y 21:

```bash
B="$HOME/.local/share/laboratorioTres"
update-alternatives --altdir "$B/alternatives" \
  --admindir "$B/estado" --log "$B/alternatives.log" \
  --install "$B/bin/java" java "$B/jdks/jdk-17/bin/java" 17 \
  --slave "$B/bin/javac" javac "$B/jdks/jdk-17/bin/javac"
```

Para inspeccionar el grupo se ejecutó:

```bash
update-alternatives --altdir "$B/alternatives" \
  --admindir "$B/estado" --display java
readlink -f "$B/bin/java"
readlink -f "$B/bin/javac"
```

La captura 07 muestra el grupo registrado, sus tres opciones y los enlaces seleccionados. JAVA_HOME no se actualiza automáticamente por cambiar alternatives; por eso el script lo exporta de forma explícita.

## 7. Variables de entorno: demostración y utilidad

Una variable de entorno es un par nombre-valor que un proceso puede transmitir a sus hijos. Una variable ordinaria de Bash no se exporta automáticamente. export la incorpora al entorno que heredarán los procesos iniciados después.

JAVA_HOME identifica la carpeta del JDK seleccionado y puede ser utilizada por herramientas de desarrollo. PATH es una lista de directorios donde la terminal busca comandos, de izquierda a derecha. Cambiar solo JAVA_HOME no garantiza que el comando java use ese JDK: la búsqueda depende de PATH.

El script coloca primero el directorio bin del JDK seleccionado y después el directorio de enlaces privados. Esta ruta directa mantiene cada terminal coordinada con su JAVA_HOME aunque otra terminal cambie los enlaces compartidos de alternatives. Al volver a seleccionar una versión, se retiran las rutas anteriores del laboratorio para evitar duplicarlas.

Se comprobó la versión efectiva con java --version y javac --version. command -v java indica qué archivo resolverá Bash; readlink -f permite seguir los enlaces simbólicos hasta su destino final. El programa de ejemplo muestra además java.home, propiedad de la JVM, y JAVA_HOME, variable heredada: no son el mismo mecanismo.

Demostración 1: herencia hacia un proceso hijo.

```bash
DEMO_LOCAL="mensaje del laboratorio"
bash -c 'echo "${DEMO_LOCAL:-no heredada}"'
export DEMO_LOCAL
bash -c 'echo "$DEMO_LOCAL"'
```

Sin export, el hijo mostró no heredada. Después de exportar, mostró mensaje del laboratorio. En la captura 08 también se ve el JAVA_HOME que el hijo recibió y el primer directorio de PATH.

Demostración 2: un hijo no modifica el entorno de su padre.

```bash
source ./cambiar_java.sh 11
bash ./cambiar_java.sh 21
echo "$JAVA_HOME"
java --version
source ./cambiar_java.sh 17
```

La ejecución hija mostró Java 21, pero al regresar a la terminal, JAVA_HOME y el comando java del padre siguieron en Java 11. Luego source cambió ambos a Java 17. Los enlaces de alternatives sí pueden cambiar porque son archivos compartidos; esto es diferente de transmitir una variable hacia el padre. La captura 09 muestra el resultado.

## 8. Comprobación de funcionamiento

Con cada JDK se compiló y ejecutó ejemplo/HolaVersion.java. El programa imprime la versión de Java, java.home y el JAVA_HOME heredado. Las capturas 04, 05 y 06 muestran la compilación y ejecución satisfactorias con Java 11, 17 y 21, respectivamente.

```bash
source ./cambiar_java.sh 17
mkdir -p /tmp/lab3-compilados/17
javac -d /tmp/lab3-compilados/17 ejemplo/HolaVersion.java
java -cp /tmp/lab3-compilados/17 HolaVersion
```

También se ejecutó bash verificar.sh. La prueba comprobó las tres versiones reales, sus rutas y compiladores, la compilación y ejecución, los parámetros inválidos y la ausencia de rutas duplicadas tras cambios repetidos. Terminó con TODAS LAS PRUEBAS PASARON. Su salida completa está en evidencias/verificacion.txt.

La captura 10 demuestra que se rechaza la versión 99 y la falta de parámetro con código 2, y que la terminal sigue funcionando. El programa y las pruebas corresponden a Ubuntu/WSL; la rama macOS de la guía no fue ejecutada.

## 9. Conclusión

La selección de una versión de Java combina la ubicación de los ejecutables, la coherencia del compilador y la configuración del entorno. El script automatiza esos pasos y valida los parámetros. chmod permite ejecutarlo directamente; source permite que el cambio de JAVA_HOME y PATH permanezca en la terminal actual; update-alternatives coordina los enlaces privados de java y javac.

Se entregan el selector, el instalador, la prueba, el ejemplo Java, el documento y las capturas. Los JDK permanecen instalados en la carpeta personal del usuario y no se incluyen sus binarios en el ZIP de la entrega.

## Capturas de las pruebas

**Figura 1.** Ubuntu/WSL y tres JDK instalados: 11, 17 y 21.

![Ubuntu/WSL y tres JDK instalados: 11, 17 y 21.](evidencias/01_tres_jdks.png)

**Figura 2.** Script abierto con nano; editor interactivo real.

![Script abierto con nano; editor interactivo real.](evidencias/02_editor_nano.png)

**Figura 3.** Cambio del permiso de ejecución y script ejecutado con parámetro 11.

![Cambio del permiso de ejecución y script ejecutado con parámetro 11.](evidencias/03_chmod_ejecucion.png)

**Figura 4.** Java 11: selección, compilación y ejecución real de HolaVersion.

![Java 11: selección, compilación y ejecución real de HolaVersion.](evidencias/04_java_11.png)

**Figura 5.** Java 17: selección, compilación y ejecución real de HolaVersion.

![Java 17: selección, compilación y ejecución real de HolaVersion.](evidencias/05_java_17.png)

**Figura 6.** Java 21: selección, compilación y ejecución real de HolaVersion.

![Java 21: selección, compilación y ejecución real de HolaVersion.](evidencias/06_java_21.png)

**Figura 7.** Grupo privado de alternatives y enlace esclavo de javac.

![Grupo privado de alternatives y enlace esclavo de javac.](evidencias/07_alternatives.png)

**Figura 8.** Variables locales, exportación e herencia a un proceso hijo.

![Variables locales, exportación e herencia a un proceso hijo.](evidencias/08_variables_export.png)

**Figura 9.** Un script hijo no cambia JAVA_HOME del padre; source sí lo actualiza.

![Un script hijo no cambia JAVA_HOME del padre; source sí lo actualiza.](evidencias/09_source_y_procesos.png)

**Figura 10.** Validación de parámetros sin cerrar la terminal.

![Validación de parámetros sin cerrar la terminal.](evidencias/10_parametros_invalidos.png)
