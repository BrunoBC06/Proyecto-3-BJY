/* All GPX text is inserted as textContent, never HTML. */
const labels={agua:'Agua pública',banca:'Bancas',parada:'Paradas',cruce:'Cruces',hidrante:'Hidrantes',cajero:'Cajeros',recorrido:'Recorridos',otros:'Otras observaciones'};
const colors={agua:'#087bb5',banca:'#508b37',parada:'#c27d18',cruce:'#824bad',hidrante:'#c74747',cajero:'#23897d',recorrido:'#263e72',otros:'#69777b'};
const el=id=>document.getElementById(id);
let map,group,features=[];
function popup(feature){
 const p=feature.properties,box=document.createElement('div');
 const title=document.createElement('h3');title.textContent=p.nombre;box.append(title);
 for(const value of [labels[p.categoria]||p.categoria,p.fecha?new Date(p.fecha).toLocaleString('es-CR',{timeZone:'America/Costa_Rica'}):'Sin fecha',p.autor,p.origen==='historico'?'Referencia histórica · Octubre de 2026':'Registro de campo',p.descripcion]){
  if(value){const line=document.createElement('p');line.textContent=value;box.append(line);}
 }
 for(const m of p.multimedia||[]){
  const u=new URL(m.url,document.baseURI);if(u.origin!==location.origin||!u.pathname.startsWith(new URL('media/',document.baseURI).pathname))continue;
  const item=document.createElement(m.tipo==='foto'?'img':'audio');item.src=u.href;
  if(m.tipo==='foto'){item.alt='Evidencia de '+p.nombre;item.loading='lazy';}else{item.controls=true;item.preload='none';}
  box.append(item);
 }
 return box;
}
function render(){
 group.clearLayers();const cluster=el('agrupar').checked?L.markerClusterGroup({showCoverageOnHover:false}):L.layerGroup();let points=0,routes=0;
 const query=el('buscar').value.toLocaleLowerCase('es');
 for(const f of features){
  const p=f.properties,day=p.fecha?new Date(p.fecha).toLocaleDateString('en-CA',{timeZone:'America/Costa_Rica'}):null;
  if(el('categoria').value&&p.categoria!==el('categoria').value)continue;
  if(query&&!(`${p.nombre} ${p.descripcion||''}`.toLocaleLowerCase('es').includes(query)))continue;
  if(!el('historia').checked&&p.origen==='historico')continue;
  if(!day&&!el('sinfecha').checked)continue;
  if(day&&el('desde').value&&day<el('desde').value)continue;
  const color=colors[p.categoria]||colors.otros;
  if(f.geometry.type==='Point'){
   const [lon,lat]=f.geometry.coordinates;
   const icon=L.divIcon({className:'point',html:`<span style="display:block;width:18px;height:18px;border:3px solid white;border-radius:50%;box-shadow:0 1px 5px #3458;background:${color}"></span>`,iconSize:[18,18]});
   cluster.addLayer(L.marker([lat,lon],{icon,title:p.nombre}).bindPopup(popup(f)));points++;
  }else if(el('rutas').checked){L.geoJSON(f,{style:{color,weight:4,opacity:.7}}).bindPopup(popup(f)).addTo(group);routes++;}
 }
 cluster.addTo(group);el('stats').textContent=`${points} observaciones · ${routes} segmentos visibles`;
}
async function start(){
 try{
  if(!window.L)throw Error('No se pudo cargar la biblioteca del mapa. Revise la conexión.');
  map=L.map('map').setView([10.0305,-84.2916],16);group=L.featureGroup().addTo(map);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
  const response=await fetch('datos.geojson',{cache:'no-store'});if(!response.ok)throw Error('No se encontraron los datos del mapa. Ejecute el procesamiento de GPX.');
  features=(await response.json()).features;
  for(const key of Object.keys(labels)){const option=document.createElement('option');option.value=key;option.textContent=labels[key];el('categoria').append(option);
   const line=document.createElement('p'),swatch=document.createElement('span');swatch.className='swatch';swatch.style.background=colors[key];line.append(swatch,labels[key]);el('leyenda').append(line);}
  for(const id of ['buscar','categoria','desde','sinfecha','historia','rutas','agrupar'])el(id).addEventListener(id==='buscar'?'input':'change',render);
  el('todo').onclick=()=>{el('desde').value='';el('buscar').value='';el('categoria').value='';for(const id of ['sinfecha','historia','rutas'])el(id).checked=true;render();};
  el('centrar').onclick=()=>map.setView([10.0305,-84.2916],16);render();
 }catch(error){el('error').hidden=false;el('error').textContent=error.message;el('stats').textContent='Datos pendientes de cargar';}
}
start();
