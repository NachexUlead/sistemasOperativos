"""Presentación de tablas de memoria y menú de consola."""


def memory_table(simulator):
    lines = [f"{'Partición':<10} {'Tamaño KB':>10} {'Estado':<9} {'Proceso':<16} {'No utilizada KB':>16}"]
    for partition in simulator.partitions:
        process = simulator.occupied.get(partition.id)
        state = 'Ocupada' if process else 'Libre'
        unused = partition.size - (process.size if process else 0)
        lines.append(f'{partition.id:<10} {partition.size:>10} {state:<9} '
                     f'{process.id if process else "-":<16} {unused:>16}')
    if not simulator.partitions:
        lines.append('Sin particiones configuradas.')
    lines.append('No utilizada: fragmentación interna si está ocupada; capacidad si está libre.')
    return '\n'.join(lines)


def waiting_table(simulator):
    return 'Cola de espera: ' + (', '.join(f'{p.id} ({p.size} KB)' for p in simulator.waiting) or 'vacía')


def statistics_table(simulator):
    s = simulator.statistics()
    return (f"Memoria total: {s['total']} KB\nMemoria utilizada por procesos: {s['used']} KB\n"
            f"Memoria libre: {s['free']} KB\nFragmentación interna: {s['fragmentation']} KB\n"
            f"Utilización efectiva: {s['utilization']:.2f}%\nProcesos en espera: {s['waiting']}\n"
            f"Comprobación: {s['total']} = {s['used']} + {s['fragmentation']} + {s['free']} KB")


MENU = '''
MEMORIA CON PARTICIONES FIJAS
1. Configurar particiones
2. Seleccionar estrategia
3. Crear proceso
4. Finalizar proceso
5. Consultar particiones
6. Consultar cola de espera
7. Mostrar estadísticas
8. Reiniciar simulación
9. Salir'''


def run_menu(simulator):
    while True:
        print(MENU)
        try:
            option = input('Opción: ').strip()
            if option == '1':
                count = int(input('Cantidad de particiones: '))
                if count <= 0:
                    raise ValueError('La cantidad debe ser mayor que cero.')
                specs = []
                for i in range(count):
                    identifier = int(input(f'Partición {i + 1}, identificador numérico: '))
                    size = int(input('Tamaño en KB: '))
                    specs.append((identifier, size))
                simulator.configure(specs)
                print(memory_table(simulator))
            elif option == '2':
                strategy = input('1: First Fit; 2: Best Fit: ').strip()
                if strategy not in ('1', '2'):
                    raise ValueError('Seleccione 1 o 2.')
                simulator.select_strategy('first' if strategy == '1' else 'best')
                print('Estrategia seleccionada.')
            elif option == '3':
                identifier = input('Identificador de proceso: ').strip()
                process = simulator.create(identifier, int(input('Memoria requerida en KB: ')))
                print(f'{process.id}: {process.state}; partición: {process.partition_id or "-"}')
                print(memory_table(simulator))
                print(waiting_table(simulator))
            elif option == '4':
                admitted = simulator.finish(input('Proceso que finaliza: ').strip())
                print('Admitidos desde la cola: ' + (', '.join(p.id for p in admitted) or 'ninguno'))
                print(memory_table(simulator))
                print(waiting_table(simulator))
            elif option == '5':
                print(memory_table(simulator))
                print(waiting_table(simulator))
            elif option == '6':
                print(waiting_table(simulator))
            elif option == '7':
                print(statistics_table(simulator))
            elif option == '8':
                simulator.reset()
                print('Simulación reiniciada; configure memoria y estrategia nuevamente.')
            elif option == '9':
                print('Simulación terminada.')
                return 0
            else:
                print('Opción inválida. Seleccione del 1 al 9.')
        except ValueError as error:
            print(f'Error: {error}')
        except (EOFError, KeyboardInterrupt):
            print('\nSimulación terminada.')
            return 0
