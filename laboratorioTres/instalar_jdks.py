#!/usr/bin/env python3
"""Instala Temurin JDK 11, 17 y 21 para el usuario, sin sudo ni cambiar /usr/bin.

Uso: python3 instalar_jdks.py
Requiere Linux x86_64/aarch64, Python 3.12+ e Internet. Verifica SHA-256.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import tarfile
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = Path(os.environ.get('LAB3_JAVA_DIR', str(Path.home() / '.local/share/laboratorioTres')))
VERSIONS = (11, 17, 21)


def fetch(url):
    return urlopen(Request(url, headers={'User-Agent': 'LaboratorioTres/1.0'}), timeout=120)


def install(version):
    target = BASE / 'jdks' / f'jdk-{version}'
    metadata_file = BASE / 'jdks' / f'jdk-{version}.json'
    if (target / 'bin/javac').is_file() and metadata_file.is_file():
        record = json.loads(metadata_file.read_text())
        print(f'Java {version}: ya instalado en {target}', flush=True)
        return record
    if target.exists():
        raise RuntimeError(f'{target} ya existe sin una instalación verificable. No se sobrescribe.')
    arch = {'x86_64': 'x64', 'aarch64': 'aarch64'}.get(platform.machine())
    if platform.system() != 'Linux' or not arch:
        raise RuntimeError('Este instalador está preparado para Linux x86_64 o aarch64.')
    query = urlencode(dict(architecture=arch, image_type='jdk', os='linux', vendor='eclipse'))
    api = f'https://api.adoptium.net/v3/assets/latest/{version}/hotspot?{query}'
    with fetch(api) as response:
        release = json.load(response)[0]
    package = release['binary']['package']
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f'.instalar-{version}-', dir=target.parent) as folder:
        folder = Path(folder)
        archive = folder / 'jdk.tar.gz'
        digest = sha256()
        print(f'Java {version}: descargando {package["name"]}', flush=True)
        with fetch(package['link']) as response, archive.open('wb') as output:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != package['checksum']:
            raise RuntimeError(f'Java {version}: la suma SHA-256 no coincide.')
        unpacked = folder / 'extraido'
        unpacked.mkdir()
        with tarfile.open(archive) as bundle:
            bundle.extractall(unpacked, filter='data')
        candidates = [p for p in unpacked.iterdir() if (p / 'bin/javac').is_file()]
        if len(candidates) != 1:
            raise RuntimeError(f'Java {version}: estructura de archivo inesperada.')
        shutil.move(str(candidates[0]), str(target))
    record = dict(major=version, release=release['release_name'], path=str(target),
                  url=package['link'], sha256=package['checksum'], api=api)
    metadata_file.write_text(json.dumps(record, indent=2) + '\n')
    print(f'Java {version}: instalado; SHA-256 correcto.', flush=True)
    return record


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(install, VERSIONS))
    evidence = ROOT / 'evidencias'
    evidence.mkdir(exist_ok=True)
    (evidence / 'instalacion.json').write_text(json.dumps(records, indent=2) + '\n')
    print('Instalación completa. Activar con: source ./cambiar_java.sh 17')
