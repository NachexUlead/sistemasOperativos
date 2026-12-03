# Última tarea programada: impresora 3D

Requiere **Python 3.10 o posterior**. No hay que instalar bibliotecas.
En este equipo Python está instalado en WSL. Desde Git Bash, PowerShell o CMD,
ubicado en esta carpeta, ejecutar:

```bash
wsl --exec python3 impresora_3d.py
```

Desde una terminal de Linux/WSL ejecutar:

```bash
python3 impresora_3d.py
```

Si tiene Python instalado directamente en Windows, también puede usar
`py impresora_3d.py` o `python impresora_3d.py`. El mensaje de Microsoft Store
al ejecutar `python3` desde Git Bash indica que Windows no encuentra ese intérprete;
en este equipo se utiliza el comando con `wsl` de arriba.
Seleccione BLOQUEO o COLA al iniciar; el modo se conserva hasta salir.
El menú crea automáticamente P1, P2, P3..., recibe solicitudes, libera el recurso
y muestra todos los estados. Para solicitar o liberar, escriba el identificador.
La opción 5 muestra los tres contadores finales. EOF o Ctrl+C también cierran
la sesión y muestran las estadísticas de una simulación iniciada.

Las solicitudes de procesos inexistentes, del propietario actual o de alguien
ya en cola son errores y no suman contadores. Cada reintento válido de un proceso
bloqueado cuenta como nueva solicitud. Las asignaciones automáticas FIFO suman
asignaciones exitosas, pero no nuevas solicitudes ni esperas adicionales.
Solo el propietario puede liberar. Los identificadores se aceptan sin distinguir
mayúsculas y minúsculas. No se utilizan hilos ni temporizadores.

Para reproducir el ejemplo, cree tres procesos y solicite P1, P2 y P3. Libere P1:
en BLOQUEO la impresora queda libre y P2/P3 siguen bloqueados; P3 puede reintentar.
En COLA se atiende automáticamente P2 y después P3 al liberar P2.
La comparación solicitada está en `comparacion.txt` (8 líneas).

Verificaciones opcionales:

```bash
python3 -m unittest discover -s tests -v
python3 crear_entrega.py
```

`crear_entrega.py` guarda pruebas y sesiones reales de ambos modos en
`evidencias/` y genera `entrega_ultima_programada.zip`. El archivo principal
`impresora_3d.py` es autónomo y puede ejecutarse por separado.
