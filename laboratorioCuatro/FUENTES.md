# Fuentes de consulta

Se consultó documentación primaria para interpretar las mediciones. Las trazas y
los resultados experimentales son propios, no valores tomados de estas fuentes.

- [vmstat, procps-ng](https://www.man7.org/linux/man-pages/man8/vmstat.8.html):
  procesos, memoria, swap, E/S y CPU; la primera fila resume desde el arranque y
  las siguientes corresponden al intervalo. `si` y `so` son tasas, no capacidad.
- [free, procps-ng](https://man7.org/linux/man-pages/man1/free.1.html): `available`
  estima memoria que se puede usar sin swapping e incluye memoria recuperable.
- [top, procps-ng](https://man7.org/linux/man-pages/man1/top.1.html): interpretación
  de PID, VIRT, RES, SHR y CPU de cada proceso.
- [PSI, documentación del kernel](https://www.kernel.org/doc/html/latest/accounting/psi.html):
  `some`, `full`, medias temporales y contadores acumulativos en microsegundos.
- [cgroup v2, documentación del kernel](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html):
  `memory.max`, `memory.swap.max`, `memory.events`, contadores y presión por grupo.
- [pandas.read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html):
  `chunksize` retorna un lector iterable; `low_memory=True` por sí solo no evita
  construir un DataFrame completo si no se solicita iteración.
- [Información de rendimiento de memoria en Windows](https://learn.microsoft.com/en-us/windows/win32/memory/memory-performance-information):
  memoria comprometida y límites; no confundir direcciones virtuales con RAM.
- [Introducción al archivo de paginación](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file):
  memoria comprometida, límite de compromiso y archivo de paginación de Windows.
- [Contadores de rendimiento de Windows](https://learn.microsoft.com/en-us/windows/win32/perfctrs/about-performance-counters):
  Performance Monitor, Resource Monitor y otras herramientas de captura.
- [Tamaño del archivo de paginación y contadores](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/how-to-determine-the-appropriate-page-file-size-for-64-bit-versions-of-windows):
  uso del archivo y fallos duros; los fallos de página pueden incluir datos de
  archivos, por lo que no todos prueban lecturas del pagefile.

El material de la asignatura y los scripts originales recibidos se conservan en
`material_original/`. Los resultados finales proceden de esos scripts sin
modificar. Las versiones equivalentes anteriores quedaron separadas como
pruebas preliminares y se excluyeron del análisis final.
