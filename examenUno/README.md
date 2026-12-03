# Examen uno

Abre **RESPUESTAS.pdf** para leer la resolución de las cuatro preguntas. **RESPUESTAS.docx** permite editar el documento y **RESPUESTAS.md** conserva el texto.

La respuesta parte de `programadaUno` y `programadaDos`; los conceptos que no están implementados en ellas se presentan como propuestas. La pregunta 2 se contesta corrigiendo su premisa: first fit y best fit siguen teniendo sentido en segmentación pura.

## Archivos

- `material_original/`: examen original y extracción de su texto para consulta. El PDF es la referencia si hay diferencias de espaciado en la extracción.
- `evidencias/fifo/` y `evidencias/rr_q3/`: resultados y eventos de ejecuciones reales del simulador existente.
- `evidencias/ejecucion_*.txt`: salida completa de esas ejecuciones.
- `entrega_examen_uno.zip`: paquete de esta carpeta.

## Reproducir las cifras

Desde la raíz del repositorio:

```bash
python3 programadaDos/minios.py --archivo programadaDos/procesos.csv --politica fifo --salida examenUno/evidencias/fifo
python3 programadaDos/minios.py --archivo programadaDos/procesos.csv --politica rr --quantum 3 --comparar --salida examenUno/evidencias/rr_q3
```

Las pruebas guardadas se prepararon en una carpeta temporal antes de copiar la entrega al repositorio. Sus rutas de salida reflejan esa ejecución real; sus datos proceden del código y CSV de este repo. Las cifras de memoria de los ejemplos son supuestos declarados, no campos del CSV original.

No requiere instalar paquetes. Se conservaron las tareas originales y no se implementó una administración de memoria nueva: el examen pide explicar los cambios que se harían.

## Presentación del documento

El PDF y el archivo Word usan Times New Roman de 12 puntos, texto negro, interlineado doble, márgenes de 2,54 cm, alineación izquierda, sangría de primera línea de 1,27 cm y números de página arriba a la derecha. Las tablas tienen títulos y líneas horizontales, sin cuadrícula vertical. Se omitieron la portada, las citas, la lista de referencias y el pie de página por solicitud del usuario.
