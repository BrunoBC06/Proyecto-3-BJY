"""Set layout download metadata once the team selects a repository name."""
from pathlib import Path
import argparse
import re
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('usuario')
parser.add_argument('repositorio')
args = parser.parse_args()
for value in (args.usuario, args.repositorio):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', value):
        parser.error('Utilice el nombre de usuario y repositorio, sin URL ni espacios.')
root = Path(__file__).resolve().parents[1]
metadata = ET.Element('metadata')
ET.SubElement(metadata, 'option', {'iso': 'es', 'name': 'Español'}).text = 'Servicios, mobiliario y movilidad de Tacares.'
ET.SubElement(metadata, 'github', {'username': args.usuario, 'repo': args.repositorio, 'branch': 'main'})
path = root / 'layouts/metadata/tacares.xml'
path.parent.mkdir(parents=True, exist_ok=True)
ET.indent(metadata)
ET.ElementTree(metadata).write(path, encoding='utf-8', xml_declaration=True)
(root / 'site/enlaces.json').write_text(__import__('json').dumps({
    'repositorio': f'https://github.com/{args.usuario}/{args.repositorio}',
    'mapa': f'https://{args.usuario}.github.io/{args.repositorio}/'
}, indent=2), encoding='utf-8')
print('Disposición preparada para descargar desde el repositorio elegido.')
