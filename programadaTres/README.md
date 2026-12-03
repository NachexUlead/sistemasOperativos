# Tarea programada 3: memoria con particiones fijas

Simulador interactivo de First Fit y Best Fit. Requiere **Python 3.10 o posterior**.
El simulador y las pruebas utilizan exclusivamente la biblioteca estándar.

## Ejecutar

Desde esta carpeta:

```bash
python3 memoria.py
```

En Windows con Python instalado puede usarse `py memoria.py` o `python memoria.py`.
En WSL, entrar a esta carpeta y ejecutar el comando anterior.

El menú ofrece las nueve operaciones del enunciado. Primero configurar las
particiones indicando identificador numérico positivo y tamaño entero en KB.
Después seleccionar First Fit o Best Fit y crear procesos. El orden de definición
de particiones determina First Fit; Best Fit desempata por el menor identificador
numérico. Los identificadores de procesos son texto y distinguen mayúsculas.

Para reproducir el ejemplo: configurar `(1,120), (2,300), (3,200), (4,500)`;
seleccionar First Fit; crear `P1=180`, `P2=110`, `P3=250`. La fragmentación
es 380 KB. Reiniciar con la opción 8 y repetir con Best Fit: será 80 KB.

La configuración y la estrategia se bloquean desde la primera creación válida
hasta reiniciar. Reiniciar borra particiones, procesos, cola y estrategia.
Los procesos mayores que la partición máxima se rechazan y no se registran.
Los que podrían caber pero no encuentran una partición libre esperan por llegada.
Al liberar memoria se recorre toda la cola y se permite saltar temporalmente a
quien no cabe. No se redistribuyen procesos residentes.

Se prohíben identificadores de procesos repetidos mientras estén activos
(en memoria o esperando). Un identificador finalizado se puede reutilizar;
el registro se sustituye por el nuevo proceso. No se pretende guardar un historial
persistente. Salir del programa termina la sesión.

## Archivos

- `models.py`: entidades; tamaños de particiones inmutables.
- `algorithms.py`: algoritmos de selección implementados por separado.
- `simulator.py`: validación, configuración, estados, cola y estadísticas.
- `console.py`, `memoria.py`: presentación y entrada interactiva.
- `tests/test_memory.py`: 16 pruebas, incluidas las ocho obligatorias.
- `evidencias/`: trazas reales de diez escenarios para ambas estrategias,
  resultados CSV/JSON y salida de las pruebas.
- `analisis/informe.pdf`: documento breve de análisis; `.md` es su versión editable.
- `entrega_programada_tres.zip`: entrega completa.

## Pruebas y reproducción de la entrega

```bash
python3 -m unittest discover -s tests -v
```

Para regenerar evidencias, informe y ZIP, se necesita `reportlab` solamente como
herramienta de autoría del documento (no para usar ni probar el simulador):

```bash
python3 -m pip install reportlab
python3 crear_entrega.py
```

El script comprueba primero todas las pruebas; si alguna falla, no genera una
nueva entrega. Las trazas muestran memoria, cola y estadísticas después de cada
operación. La utilización efectiva cuenta solo tamaños de procesos residentes:
`total = utilizada + fragmentación interna + libre`.

El informe incluye un contraejemplo verificado donde, después de una finalización,
Best Fit deja más fragmentación que First Fit. La fuente del ejercicio es el PDF
`Tarea Programada 3.pdf` ubicado en la carpeta superior del proyecto.

El informe sigue el formato estudiantil APA 7: papel carta, márgenes de 2,54 cm,
Times de 12 puntos, interlineado doble, sangría inicial de 1,27 cm, numeración
superior derecha, encabezados sin numeración y tablas numeradas con
título en cursiva y líneas horizontales. Las celdas de tablas usan interlineado
sencillo para facilitar su lectura. Los resultados propios se identifican en las
notas de tablas. Se omiten la portada y la sección de referencias por solicitud
del estudiante.
