from pathlib import Path
import argparse, datetime as dt, hashlib, json, math, shutil, unicodedata
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

def text(node,name):
    child=next((e for e in node if e.tag.split('}')[-1]==name),None)
    return (child.text or '').strip() if child is not None else ''

def children(node,name):
    return [e for e in node if e.tag.split('}')[-1]==name]

def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value.lower()) if not unicodedata.combining(c))

def category(value):
    label=normalized(value)
    groups={'agua':['water','agua','grifo'], 'banca':['bench','banca'],
            'parada':['bus stop','parada'], 'cruce':['zebra','cebra','crossing'],
            'hidrante':['hydrant','hidrante'], 'cajero':['atm','cajero'],
            'recorrido':['ruta','recorrido','track']}
    return next((key for key,words in groups.items() if any(w in label for w in words)),'otros')

def timestamp(value):
    if not value:return None
    parsed=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None:raise ValueError('Fecha sin zona horaria')
    return parsed.astimezone(dt.timezone.utc).isoformat().replace('+00:00','Z')

def coordinate(node):
    lat,lon=float(node.attrib['lat']),float(node.attrib['lon'])
    if not math.isfinite(lat+lon) or not (-90<=lat<=90 and -180<=lon<=180):
        raise ValueError('Coordenada inválida')
    return [lon,lat]

def build(root):
    root=Path(root).resolve();source=root/'datos';out=root/'site'
    out.mkdir(exist_ok=True)
    catalog=json.loads((root/'config/fuentes.json').read_text(encoding='utf-8'))
    features=[];warnings=[];copied=set();errors=[]
    media_base=source.resolve()
    def media(gpx,href):
        if urlsplit(href).scheme or urlsplit(href).netloc:
            warnings.append('Referencia externa omitida en '+gpx.name);return None
        target=(gpx.parent/unquote(href)).resolve()
        if not target.is_relative_to(media_base) or not target.is_file():
            warnings.append('Multimedia inexistente o fuera de datos en '+gpx.name);return None
        ext=target.suffix.lower()
        kind='foto' if ext in {'.jpg','.jpeg','.png','.webp'} else 'audio' if ext in {'.mp3','.ogg','.wav','.m4a','.3gp','.amr'} else None
        if kind is None:return None
        digest=hashlib.sha256(target.read_bytes()).hexdigest()
        dest=out/'media'/(digest+ext);dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(target,dest);copied.add(dest.name)
        return {'tipo':kind,'url':'media/'+dest.name}
    for gpx in sorted(source.rglob('*.gpx')):
        rel=gpx.relative_to(root).as_posix();meta=catalog.get(rel,{})
        try:
            raw=gpx.read_bytes()
            if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('XML con declaraciones no admitidas')
            tree=ET.fromstring(raw)
            if tree.tag.split('}')[-1]!='gpx':raise ValueError('Raíz distinta de GPX')
            identity=hashlib.sha256(rel.encode()).hexdigest()[:14]
            title=meta.get('titulo') or text(next(iter(children(tree,'metadata')),tree),'name') or gpx.stem
            common={'fuente':rel,'autor':meta.get('autor','Sin atribución confirmada'),
                    'origen':meta.get('origen','captura'),'traza':identity}
            for idx,point in enumerate(children(tree,'wpt')):
                name=text(point,'name') or title
                props={**common,'nombre':name,'categoria':category(name+' '+title),
                       'tipo':'punto','fecha':timestamp(text(point,'time')),'descripcion':text(point,'desc'),
                       'multimedia':[]}
                for item in children(point,'link'):
                    m=media(gpx,item.attrib.get('href',''))
                    if m:props['multimedia'].append(m)
                # Explicit legacy associations come from a reviewed catalog, never nearest-distance guessing.
                for item in meta.get('multimedia',[]):
                    if item.get('waypoint')==idx:
                        m=media(gpx,item['archivo'])
                        if m:props['multimedia'].append(m)
                features.append({'type':'Feature','id':identity+'-p'+str(idx),'geometry':{'type':'Point','coordinates':coordinate(point)},'properties':props})
            for typ in ['trk','rte']:
                for ti,track in enumerate(children(tree,typ)):
                    segments=children(track,'trkseg') if typ=='trk' else [track]
                    for si,seg in enumerate(segments):
                        pts=children(seg,'trkpt' if typ=='trk' else 'rtept')
                        coords=[coordinate(p) for p in pts]
                        dates=[timestamp(text(p,'time')) for p in pts if text(p,'time')]
                        if len(coords)<2:continue
                        props={**common,'nombre':title,'categoria':meta.get('categoria',category(title)),
                               'tipo':'recorrido','fecha':max(dates) if dates else None,
                               'inicio':min(dates) if dates else None,'multimedia':[]}
                        for item in meta.get('multimedia', []):
                            if item.get(typ) == ti and item.get('segmento') == si:
                                attachment = media(gpx, item['archivo'])
                                if attachment:
                                    props['multimedia'].append(attachment)
                        features.append({'type':'Feature','id':f'{identity}-{typ}{ti}-{si}',
                                         'geometry':{'type':'LineString','coordinates':coords},'properties':props})
        except (ET.ParseError,ValueError,KeyError,OSError) as exc:
            errors.append({'archivo':rel,'error':str(exc)})
    if errors:raise ValueError(json.dumps(errors,ensure_ascii=False,indent=2))
    payload={'type':'FeatureCollection','features':features}
    dest=out/'datos.geojson';tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf-8');tmp.replace(dest)
    media_dir=out/'media'
    if media_dir.exists():
        for old in media_dir.iterdir():
            if old.is_file() and old.name not in copied:old.unlink()
    counts={'puntos':sum(f['properties']['tipo']=='punto' for f in features),
            'segmentos':sum(f['properties']['tipo']=='recorrido' for f in features),
            'trazas':len({f['properties']['traza'] for f in features if f['properties']['tipo']=='recorrido'}),
            'multimedia':len(copied),'advertencias':warnings,
            'fuentes_historicas':sum(1 for v in catalog.values() if v.get('origen')=='historico')}
    (out/'resumen.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8')
    return counts

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args();print(json.dumps(build(args.root),ensure_ascii=False,indent=2))
