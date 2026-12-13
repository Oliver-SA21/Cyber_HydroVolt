import { Router } from 'express';
import { db } from '../config/database.js';
import { autenticarSesion } from '../middlewares/auth.js';

const router = Router();
router.use(autenticarSesion);
router.use((req,res,next) => {
  if (!['ADMIN','ANALISTA'].includes(req.usuario?.role_code)) return res.status(403).json({error:'No tienes permiso para Inteligencia Artificial.'});
  next();
});
const handle = fn => async (req,res,next) => { try { await fn(req,res); } catch(e){next(e);} };
const classLabel = {normal:'Normal',anomaly:'Anómalo',attack:'Ataque'};
const toClient = r => ({
  id:String(r.prediction_id),
  hora:new Date(r.created_at).toLocaleTimeString('es-MX',{hour:'2-digit',minute:'2-digit',timeZone:'America/Mexico_City'}),
  fecha:r.created_at,
  lectura:r.input_label,
  clase:classLabel[r.predicted_class],
  confianza:Number(r.confidence),
  modelo:r.model_name,
  simulada:r.prediction_origin==='simulator',
  detalle:typeof r.result_json === 'string' ? JSON.parse(r.result_json) : r.result_json,
});

router.get('/resumen', handle(async (_req,res) => {
  const [[counts],[recent]] = await Promise.all([
    db.execute(`SELECT COUNT(*) total,
      SUM(predicted_class='normal') normales,
      SUM(predicted_class='anomaly') anomalias,
      SUM(predicted_class='attack') ataques
      FROM tb_ai_predictions`),
    db.execute(`SELECT p.prediction_id,p.created_at,p.input_label,p.predicted_class,p.confidence,p.prediction_origin,p.result_json,m.model_name
      FROM tb_ai_predictions p JOIN tb_ai_models m ON m.model_id=p.model_id
      ORDER BY p.prediction_id DESC LIMIT 60`)
  ]);
  res.json({conteos:{total:Number(counts[0].total),normales:Number(counts[0].normales||0),anomalias:Number(counts[0].anomalias||0),ataques:Number(counts[0].ataques||0)},lecturas:recent.map(toClient)});
}));

router.get('/modelos', handle(async (_req,res) => {
  const [rows] = await db.execute(`SELECT model_id,model_code,model_name,algorithm,model_version,model_status,metric_origin,
    precision_score,recall_score,f1_score,training_seconds FROM tb_ai_models ORDER BY model_id`);
  res.json({modelos:rows.map(r=>({id:r.model_id,nombre:r.model_name,codigo:r.model_code,algoritmo:r.algorithm,version:r.model_version,estado:r.model_status,origenMetricas:r.metric_origin,precision:r.precision_score===null?null:Number(r.precision_score),recall:r.recall_score===null?null:Number(r.recall_score),f1:r.f1_score===null?null:Number(r.f1_score),tiempo:r.training_seconds==null?'N/D':`${Number(r.training_seconds)} s`}))});
}));
router.get('/modelos/:id', handle(async (req,res)=> {
 const id=Number(req.params.id);if(!Number.isSafeInteger(id)||id<=0)return res.status(400).json({error:'ID inválido.'});
 const [r]=await db.execute('SELECT * FROM tb_ai_models WHERE model_id=? LIMIT 1',[id]);
 if(!r.length)return res.status(404).json({error:'Modelo no encontrado.'});res.json({modelo:r[0]});
}));
router.get('/clasificaciones',handle(async(req,res)=>{
 const limit=Math.max(1,Math.min(300,Number(req.query.limit)||60));
 const [r]=await db.query(`SELECT p.prediction_id,p.created_at,p.input_label,p.predicted_class,p.confidence,p.prediction_origin,p.result_json,m.model_name
 FROM tb_ai_predictions p JOIN tb_ai_models m ON m.model_id=p.model_id ORDER BY p.prediction_id DESC LIMIT ${limit}`);
 res.json({items:r.map(toClient)});
}));
router.get('/datasets',handle(async(_req,res)=>{
 const [r]=await db.execute('SELECT dataset_id,dataset_code,dataset_name,data_origin,record_count,description,created_at FROM tb_ai_datasets ORDER BY dataset_id');res.json({datasets:r});
}));
router.get('/entrenamientos',handle(async(_req,res)=>{
 const [r]=await db.execute(`SELECT t.training_id,t.run_type,t.run_status,t.started_at,t.finished_at,t.precision_score,t.recall_score,t.f1_score,m.model_name,d.dataset_name
 FROM tb_ai_training_runs t JOIN tb_ai_models m ON m.model_id=t.model_id LEFT JOIN tb_ai_datasets d ON d.dataset_id=t.dataset_id ORDER BY t.training_id DESC LIMIT 50`);res.json({items:r});
}));
router.get('/entrenamientos/:id',handle(async(req,res)=>{
 const id=Number(req.params.id);if(!Number.isSafeInteger(id)||id<=0)return res.status(400).json({error:'ID inválido.'});
 const [r]=await db.execute('SELECT * FROM tb_ai_training_runs WHERE training_id=?',[id]);if(!r.length)return res.status(404).json({error:'Ejecución no encontrada.'});res.json({ejecucion:r[0]});
}));
router.post('/clasificar',handle(async(req,res)=>{
 const {modelo,clase,confianza,lectura,detalle,variables}=req.body??{};
 const classes={Normal:'normal','Anómalo':'anomaly',Ataque:'attack'};
 const confidence=Number(confianza);
 if(typeof modelo!=='string'||!classes[clase]||typeof lectura!=='string'||!lectura.trim()||lectura.length>120||!Number.isFinite(confidence)||confidence<0||confidence>1||!variables||typeof variables!=='object'||Array.isArray(variables)||JSON.stringify(variables).length>3500||JSON.stringify(detalle??{}).length>6000){return res.status(400).json({error:'Datos de simulación inválidos.'});}
 const [rows]=await db.execute('SELECT model_id FROM tb_ai_models WHERE model_name=? LIMIT 1',[modelo]);
 if(!rows.length)return res.status(400).json({error:'Modelo no registrado.'});
 const [result]=await db.execute(`INSERT INTO tb_ai_predictions (model_id,generated_by,input_label,predicted_class,confidence,prediction_origin,input_json,result_json)
 VALUES (?,?,?,?,?,'simulator',?,?)`,[rows[0].model_id,req.usuario.user_id,lectura.trim(),classes[clase],confidence,JSON.stringify(variables),JSON.stringify(detalle??{})]);
 res.status(201).json({id:String(result.insertId),origen:'simulator',mensaje:'Clasificación simulada guardada en MySQL.'});
}));
router.post('/entrenamientos',handle(async(req,res)=>{
 const {modelo,configuracion}=req.body??{};
 if(typeof modelo!=='string'||!configuracion||typeof configuracion!=='object'||Array.isArray(configuracion)||JSON.stringify(configuracion).length>3000)return res.status(400).json({error:'Configuración inválida.'});
 const [models]=await db.execute('SELECT model_id FROM tb_ai_models WHERE model_name=? LIMIT 1',[modelo]);
 if(!models.length)return res.status(400).json({error:'Modelo no registrado.'});
 const codigo=String(configuracion.dataset||'').includes('v2')?'SIM-V2':'SIM-V1';
 const [datasets]=await db.execute('SELECT dataset_id FROM tb_ai_datasets WHERE dataset_code=? LIMIT 1',[codigo]);
 const [result]=await db.execute(`INSERT INTO tb_ai_training_runs (model_id,dataset_id,initiated_by,run_type,parameters_json)
 VALUES (?,?,?,'simulation',?)`,[models[0].model_id,datasets[0]?.dataset_id??null,req.usuario.user_id,JSON.stringify(configuracion)]);
 res.status(201).json({id:String(result.insertId),tipo:'simulation',mensaje:'Ejecución de demostración guardada (no se entrenó ningún modelo).'});
}));
export default router;
