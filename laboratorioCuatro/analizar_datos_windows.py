"""Adaptador Windows del analizador original: misma consulta, medición con API de Windows."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import os
import runpy
import sys
import types


def install_windows_resource_adapter():
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
            'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
            'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

    def usage(_):
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        # El original espera KiB y divide entre 1024 para mostrar MiB.
        return types.SimpleNamespace(ru_maxrss=counters.PeakWorkingSetSize/1024)

    module = types.ModuleType('resource')
    module.RUSAGE_SELF = 0
    module.getrusage = usage
    sys.modules['resource'] = module

    class MemoryStatus(ctypes.Structure):
        _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in ('ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile',
            'ullAvailPageFile', 'ullTotalVirtual', 'ullAvailVirtual', 'ullAvailExtendedVirtual')]
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MemoryStatus)]
    kernel.GlobalMemoryStatusEx.restype = wintypes.BOOL

    def available():
        state = MemoryStatus()
        state.dwLength = ctypes.sizeof(state)
        if not kernel.GlobalMemoryStatusEx(ctypes.byref(state)):
            return None
        return int(state.ullAvailPhys)
    return available


if __name__ == '__main__':
    available = install_windows_resource_adapter() if os.name == 'nt' else None
    namespace = runpy.run_path(str(Path(__file__).with_name('analizar_datos.py')), run_name='docente_windows')
    if available:
        namespace['main'].__globals__['memoria_disponible_aprox'] = available
    try:
        raise SystemExit(namespace['main']())
    except MemoryError:
        print('Memoria insuficiente: Python recibió MemoryError.', file=sys.stderr)
        raise SystemExit(2)
