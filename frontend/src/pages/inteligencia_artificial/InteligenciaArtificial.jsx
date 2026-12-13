import './css/InteligenciaArtificial.css';

import React,{useState} from 'react';
import {useIaApi,iaRequest} from './useIaApi.js';
import {Titulo,Caja,Tabla,Etiqueta,Boton,Metricas } from './ElementosIA.jsx';
import SimularLectura from './SimularLectura.jsx';
import { useSimulacion } from '../../context/SimulacionContext.jsx';
import DetalleModelo from './DetalleModelo.jsx';
import MatrizConfusion from './MatrizConfusion.jsx';
import EntrenarModelo from './EntrenarModelo.jsx';
import DetalleClasificacion from './DetalleClasificacion.jsx';
import DatosEntrenamiento from './DatosEntrenamiento.jsx';

export default function InteligenciaArtificial({onNavigate}){
 const {abrirAlerta}=useSimulacion();
 const {resumen,modelos,error,cargando,recargar}=useIaApi();
 const lecturas=resumen?.lecturas || [];
 const conteos=resumen?.conteos || {total:0,normales:0,anomalias:0,ataques:0};
 const modelosVista=modelos.map(m=>({...m,precision:m.precision??0,recall:m.recall??0,f1:m.f1??0}));
 const [vista,setVista]=useState('resumen');
 const [modelo,setModelo]=useState('Red neuronal');
 const [activo,setActivo]=useState('Red neuronal');
 const [registro,setRegistro]=useState(null);
 const [mensaje,setMensaje]=useState('');

 const regresar=()=>{
  setVista('resumen');
  setMensaje('');
 };

 const abrir=(v,n)=>{
  if(n)setModelo(n);
  setVista(v);
  setMensaje('');
 };

 return <div className="ia-root anim-scope">


 <div className="anim-vista" key={vista}>

 {vista==='resumen'?<>
  <Titulo extra="SVM · KNN · Red neuronal">
   Inteligencia Artificial
  </Titulo>

  <p className="ia-muted ia-note">
   Fase 1 · Clasificaciones simuladas almacenadas en MySQL. Las métricas de los modelos son ilustrativas, no provienen de entrenamientos reales.
  </p>

  {error && <p className="ia-error" role="alert">Error al consultar MySQL: {error}</p>}
  {cargando && <p className="ia-muted">Consultando las tablas de IA...</p>}
  <Metricas items={[
   {label:'Lecturas clasificadas',value:String(conteos.total)},
   {label:'Normales',value:String(conteos.normales)},
   {label:'Anómalas',value:String(conteos.anomalias),color:'#93550c'},
   {label:'Ataques',value:String(conteos.ataques),color:'#b82e2e'}
  ]}/>

  <Caja className="ia-model-summary">
   <Tabla headers={[
    'Algoritmo',
    'Precisión',
    'Recall',
    'F1-score',
    'Tiempo de entrenamiento',
    ''
   ]}>
    {modelosVista.map(m=>
     <tr
      className={m.nombre===activo?'highlight clickable':'clickable'}
      key={m.nombre}
      onClick={()=>abrir('modelo',m.nombre)}
     >
      <td>{m.nombre}</td>
      <td>{m.origenMetricas === "illustrative" ? `${m.precision.toFixed(2)}*` : m.precision.toFixed(2)}</td>
      <td>{m.origenMetricas === "illustrative" ? `${m.recall.toFixed(2)}*` : m.recall.toFixed(2)}</td>
      <td>{m.origenMetricas === "illustrative" ? `${m.f1.toFixed(2)}*` : m.f1.toFixed(2)}</td>
      <td>{m.tiempo}</td>
      <td>
       <button
        type="button"
        className="ia-inline-link"
        onClick={e=>{
         e.stopPropagation();
         abrir('modelo',m.nombre);
        }}
       >
        {m.nombre===activo?'Activo (demo) ›':'Ver ›'}
       </button>
      </td>
     </tr>
    )}
   </Tabla>
  </Caja>
  <p className="ia-muted" style={{margin:"0 0 12px"}}>* Métricas ilustrativas del catálogo; no corresponden a entrenamiento ejecutado.</p>

  <div className="ia-two ia-overview">

   <Caja>
    <h2>Comparación de métricas</h2>

    <p className="ia-legend">
     🟦 Precisión　🔵 Recall　🔷 F1
    </p>

    <div style={{
     height:310,
     display:'flex',
     alignItems:'flex-end',
     justifyContent:'space-around',
     borderBottom:'1px solid #dce8f6',
     gap:12,
     padding:'20px 12px 0'
    }}>
     {modelosVista.map((m,mi)=>
      <button
       type="button"
       className="anim-nolift"
       key={m.nombre}
       onClick={()=>abrir('modelo',m.nombre)}
       title={'Ver '+m.nombre}
       style={{
        border:0,
        background:'transparent',
        display:'flex',
        flex:1,
        alignItems:'flex-end',
        flexDirection:'column',
        justifyContent:'flex-end',
        height:'100%',
        minWidth:0,
        cursor:'pointer'
       }}
      >
       <div style={{
        width:'100%',
        height:'90%',
        display:'flex',
        alignItems:'flex-end',
        gap:3,
        justifyContent:'center'
       }}>
        {[m.precision,m.recall,m.f1].map((v,i)=>
         <div
          key={i}
          className="anim-barra-v"
          style={{
           background:['#b6d5f5','#3b8fe0','#154e88'][i],
           width:'28%',
           height:(v*100)+'%',
           animationDelay:`${0.15+mi*0.12+i*0.06}s`
          }}
          title={`${v.toFixed(2)}`}
         />
        )}
       </div>

       <span style={{
        textAlign:'center',
        width:'100%',
        fontSize:14,
        marginTop:10,
        whiteSpace:'nowrap'
       }}>
        {m.nombre}
       </span>
      </button>
     )}
    </div>
   </Caja>

   <Caja className="ia-box-no-pad">
    <h2>Clasificación reciente</h2>

    <Tabla headers={[
     'Hora',
     'Lectura',
     'Clase',
     'Confianza'
    ]}>
     {lecturas.slice(0,6).map((r,i)=>
      <tr
       className={(i===0&&r.simulada?'highlight ':'')+'clickable'}
       key={r.id}
       onClick={()=>{
        setRegistro(r);
        abrir('clasificacion');
       }}
      >
       <td>{r.hora}</td>
       <td>{r.lectura}</td>
       <td><Etiqueta text={r.clase}/></td>
       <td>{r.confianza.toFixed(2)}</td>
      </tr>
     )}
    </Tabla>

    {!lecturas.length && <p className="ia-muted" style={{padding:'12px 24px'}}>Todavía no hay clasificaciones guardadas en MySQL. Usa «Simular lectura» para registrar la primera.</p>}
    <p className="ia-muted" style={{
     padding:'12px 24px 0',
     margin:0
    }}>
     Mostrando las últimas {Math.min(6,lecturas.length)} de {lecturas.length} lecturas
    </p>

    <div style={{
     padding:20,
     display:'flex',
     flexWrap:'wrap',
     gap:10
    }}>
     <Boton principal onClick={()=>abrir('simular')}>
      Simular lectura
     </Boton>

     <Boton onClick={()=>abrir('matriz','Red neuronal')}>
      Ver matriz de confusión
     </Boton>

     <Boton onClick={()=>abrir('datos')}>
      Datos de entrenamiento
     </Boton>

     <Boton onClick={()=>abrir('entrenar',activo)}>
      Entrenar modelo
     </Boton>
    </div>
   </Caja>

  </div>

  {mensaje&&<p className="ia-notice">{mensaje}</p>}

 </>:vista==='simular'?

  <SimularLectura
   modelo={activo}
   onPersist={async r => {
    const info=await iaRequest('/clasificar',{method:'POST',body:JSON.stringify({modelo:r.modelo,clase:r.clase,confianza:r.confianza,lectura:r.lectura,detalle:r.detalle,variables:r.detalle?.variables?.reduce((o,v)=>({...o,[v.clave]:v.valor}),{})||{sin_detalle:true}})});
    await recargar();return info;
   }}
   onBack={regresar}
   onDetalle={r=>{
    setRegistro(r);
    abrir('clasificacion');
   }}
   onAlerta={id=>{
    abrirAlerta(id);
    onNavigate?.('Centro de alertas');
   }}
  />

 :vista==='modelo'?

  <DetalleModelo
   nombre={modelo}
   modeloDatos={modelos.find(m=>m.nombre===modelo)}
   activo={activo}
   onBack={regresar}
   onMatrix={n=>abrir('matriz',n)}
   onTrain={n=>abrir('entrenar',n)}
   onUse={n=>{
    setActivo(n);
    setMensaje(`Modelo ${n} seleccionado para la demostración; no se actualizó un modelo real.`);
    regresar();
    setMensaje(`Modelo ${n} seleccionado solo en esta sesión.`);
   }}
  />

 :vista==='matriz'?

  <MatrizConfusion
   inicial={modelo}
   onBack={regresar}
  />

 :vista==='entrenar'?

  <EntrenarModelo
   onPersist={async cfg => iaRequest('/entrenamientos',{method:'POST',body:JSON.stringify({modelo:cfg.modelo,configuracion:cfg})})}
   modeloInicial={modelo}
   onBack={regresar}
   onDetails={n=>abrir('modelo',n)}
   onCompare={regresar}
   onUse={setActivo}
  />

 :vista==='clasificacion'?

  <DetalleClasificacion
   registro={registro}
   onBack={regresar}
   onNavigate={onNavigate}
  />

 :

  <DatosEntrenamiento onBack={regresar}/>

 }

 </div>
 </div>;
}
