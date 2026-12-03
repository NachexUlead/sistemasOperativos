Administración de memoria mediante particiones fijas: comparación de First Fit y Best Fit

Requisitos y caso base: consigna de la tarea. Resultados: simulación propia.

Estructuras y reglas

Cada partición es una dataclass inmutable con identificador numérico y tamaño en KB. Una tupla conserva el orden de definición. Los procesos guardan identificador, tamaño, estado y partición asignada. Un diccionario relaciona cada partición ocupada con su único proceso; otro permite buscar procesos por identificador. La lista de espera conserva el orden de llegada.

Al finalizar un proceso se libera su partición y se recorre toda la cola: quien no cabe permanece esperando, pero no bloquea a los siguientes. No se mueven procesos residentes. Un proceso mayor que cualquier partición se rechaza sin agregarlo a la cola. La configuración y estrategia quedan bloqueadas desde la primera creación válida hasta reiniciar.

Algoritmos separados

First Fit recorre las particiones en su orden de definición y retorna la primera libre con capacidad suficiente. Best Fit examina todas las libres suficientes y minimiza el par (tamaño, identificador), resolviendo empates por el menor identificador. Ambos requieren O(n) tiempo por intento; revisar m procesos pendientes cuesta O(mn).

Comparación del ejemplo del enunciado

Particiones en orden: 1=120, 2=300, 3=200 y 4=500 KB. Llegadas: P1=180, P2=110 y P3=250 KB. La Tabla 1 presenta los resultados de ambas estrategias.

Tabla 1
Comparación de las estrategias en el ejemplo del enunciado
Resultado | First Fit | Best Fit
Particiones de P1 / P2 / P3 | 2 / 1 / 4 | 3 / 1 / 2
Memoria utilizada | 540 KB | 540 KB
Fragmentación interna | 380 KB | 80 KB
Memoria libre | 200 KB | 500 KB
Utilización efectiva | 48.21% | 48.21%


Best Fit reduce 300 KB de fragmentación en este ejemplo. La utilización efectiva es igual porque ambos alojan los mismos 540 KB sobre un total de 1120 KB. Se verifica 1120=540+380+200 y 1120=540+80+500.

Pruebas y evidencias

Escenarios obligatorios

Se ejecutaron los ocho escenarios con ambos algoritmos. Las trazas incluyen cada operación, tabla de memoria, cola y estadísticas. La Tabla 2 resume los resultados. Los archivos 01 a 08 de evidencias/ permiten reproducir y revisar cada resultado.

Tabla 2
Resultados de los ocho escenarios obligatorios
Caso | Configuración y operaciones (KB) | Resultado observado
1. Ajuste exacto | [120,300,200,500]; crear P=120. | Partición 1; fragmentación 0 KB.
2. Varias opciones | [120,300,200,500]; crear P=180. | FF: partición 2, 120 KB internos. BF: partición 3, 20 KB internos.
3. No cabe en libres | [100,200]; crear A=180, B=150. | B espera; quedan 100 KB libres.
4. Demasiado grande | [120,300,200,500]; crear X=501. | X rechazado; no ocupa memoria ni entra en cola.
5. Todas ocupadas | [100,200]; crear A=100, B=200, C=50. | C espera; memoria libre 0 KB.
6. Liberar y admitir | [100]; crear A=80, B=70; finalizar A. | B pasa de espera a partición 1; fragmentación 30 KB.
7. Libre total suficiente | [100,100,300]; crear A=300, B=150. | B espera aunque hay 200 KB libres en dos particiones.
8. Comparar algoritmos | [120,300,200,500]; crear 180,110,250. | FF: 380 KB internos. BF: 80 KB internos.


Verificación adicional

La suite contiene 16 pruebas automatizadas: las ocho obligatorias y ocho adicionales. Incluye desempate numérico con identificadores 10 y 2; rechazo de duplicados, tamaños y operaciones inválidos; reinicio; bloqueo de configuración; salto de un proceso que no cabe sin alterar el orden restante; menú completo y 600 operaciones aleatorias reproducibles para comprobar conservación de memoria y consistencia entre procesos, cola y particiones.

El escenario 10 libera una partición de 100 KB: C=250 sigue esperando, D=80 ingresa y E=90 conserva su lugar detrás de C. El registro de unittest está en evidencias/pruebas.txt. La tabla comparativa completa se guarda en evidencias/comparacion.csv y resultados.json.

Preguntas de análisis

¿Por qué aplicar estos algoritmos a particiones fijas?

Son reglas para elegir entre espacios libres capaces de contener un proceso. Pueden seleccionar particiones fijas completas aunque no haya división ni fusión de huecos. La adaptación cambia la unidad de asignación: se reserva toda la partición y el sobrante permanece dentro de ella.

¿Por qué no compartir el sobrante?

El modelo permite exactamente un proceso por partición. Su espacio sobrante es fragmentación interna, no una partición libre independiente. Compartirlo exigiría subdividir la partición o administrar varios procesos y límites internos, cambiando las reglas solicitadas.

¿Cuándo puede Best Fit producir más fragmentación total?

Best Fit minimiza el desperdicio de la asignación actual, pero no garantiza el menor total futuro. Las decisiones previas y el orden de finalización pueden dejar procesos residentes en particiones diferentes. Contraejemplo ejecutado: particiones 1=300 y 2=200 KB; crear A=100, crear B=180 y finalizar A. La Tabla 3 muestra la secuencia y sus asignaciones.

Tabla 3
Contraejemplo de mayor fragmentación interna con Best Fit
Momento | First Fit | Best Fit
Crear A=100 | A en 1 (300 KB) | A en 2 (200 KB)
Crear B=180 | B en 2 (200 KB) | B en 1 (300 KB)
Finalizar A | B queda con 20 KB internos | B queda con 120 KB internos


Ambos mantienen únicamente B y utilizan 180 KB. First Fit tiene 300 KB libres y Best Fit 200 KB libres: 500=180+20+300 frente a 500=180+120+200. No hay migración para corregir la decisión previa. Las trazas del escenario 09 confirman el caso.

¿Puede haber memoria libre suficiente y fallar la asignación?

Sí. Con particiones de 100, 100 y 300 KB, si la de 300 está ocupada, un proceso de 150 KB espera. Hay 200 KB libres en total, pero ninguna partición libre individual alcanza 150 KB. No se suman particiones para alojar un proceso ni se cuenta fragmentación interna como memoria disponible.

¿Qué cambiaría al distribuir un proceso entre particiones?

Se reducirían algunas esperas causadas por insuficiencia de una sola partición, pero cada proceso necesitaría una lista de asignaciones, traducción de direcciones y liberación coordinada de todas sus partes. Se abandonaría la correspondencia de un proceso por partición. Según el diseño, se avanzaría hacia un modelo de bloques, segmentación o paginación; esto no elimina automáticamente el desperdicio ni equivale por sí solo a implementar paginación.
