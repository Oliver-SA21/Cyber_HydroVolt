import {useCallback,useEffect,useState} from 'react';
export async function iaRequest(path,options={}) {
  const response=await fetch(`/api/ia${path}`,{
    credentials:'same-origin',
    ...options,
    headers:{...(options.body?{'Content-Type':'application/json'}:{}),...(options.headers||{})}
  });
  const data=await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(data.error||`Error consultando IA (${response.status})`);
  return data;
}
export function useIaApi(){
 const [resumen,setResumen]=useState(null);
 const [modelos,setModelos]=useState([]);
 const [error,setError]=useState('');
 const [cargando,setCargando]=useState(true);
 const recargar=useCallback(async()=>{
  try{
   const [r,m]=await Promise.all([iaRequest('/resumen'),iaRequest('/modelos')]);
   setResumen(r);setModelos(m.modelos||[]);setError('');
  }catch(e){setError(e.message);}finally{setCargando(false);}
 },[]);
 useEffect(()=>{recargar();const t=setInterval(recargar,15000);return()=>clearInterval(t);},[recargar]);
 return {resumen,modelos,error,cargando,recargar};
}
