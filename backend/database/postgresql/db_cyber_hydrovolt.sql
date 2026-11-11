-- ============================================================================
-- BASE DE DATOS: db_cyber_hydrovolt (Adaptación COMPLETA para PostgreSQL)
-- Incluye: Esquema (01), Roles/Accesos (02) y Datos Demo (03)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. TIPOS ENUMERADOS
-- ----------------------------------------------------------------------------
CREATE TYPE enum_table_operation AS ENUM('Create','Read','Update','Delete');
CREATE TYPE enum_criticidad AS ENUM('Informativa','Baja','Media','Alta','Critica');
CREATE TYPE enum_criticidad_activo AS ENUM('Baja','Media','Alta','Critica');
CREATE TYPE enum_estado_operativo AS ENUM('Operativo','Degradado','Aislado','Mantenimiento','Fuera_de_servicio');
CREATE TYPE enum_api_client_tipo AS ENUM('Simulador','Gateway_IoT','Motor_Deteccion','Dashboard','Integracion');
CREATE TYPE enum_tipo_zona AS ENUM('Region','Cuenca','Municipio','Localidad','Sector','Otro');
CREATE TYPE enum_origen_dato AS ENUM('SIMULADO','REAL','PUBLICO');
CREATE TYPE enum_tipo_turbina AS ENUM('Pelton','Francis','Kaplan','Otra');
CREATE TYPE enum_tipo_maniobra AS ENUM('Arranque','Paro','Cambio_consigna','Maniobra_compuerta','Maniobra_interruptor','Mantenimiento','Otra');
CREATE TYPE enum_estado_maniobra AS ENUM('Solicitada','Autorizada','Rechazada','Ejecutada','Cancelada','Vencida');
CREATE TYPE enum_protocolo AS ENUM('Modbus_TCP','OPC_UA','MQTT','DNP3','IEC_61850','IEC_104','HTTP_REST','Otro');
CREATE TYPE enum_estado_conexion AS ENUM('En_linea','Sin_comunicacion','Desconocido');
CREATE TYPE enum_tipo_evento_op AS ENUM('Arranque','Paro','Disparo','Maniobra_compuerta','Maniobra_interruptor','Cambio_consigna','Vertido','Alarma_proceso','Mantenimiento_inicio','Mantenimiento_fin','Otro');
CREATE TYPE enum_origen_orden AS ENUM('Local','Automatico','SCADA_remoto','Desconocido');
CREATE TYPE enum_tipo_dato AS ENUM('Analogica','Digital');
CREATE TYPE enum_tipo_escenario AS ENUM('Normal','Falla_operativa','Ciberataque','Mixto');
CREATE TYPE enum_estado_lote AS ENUM('Procesando','Completado','Parcial','Fallido');
CREATE TYPE enum_calidad AS ENUM('Buena','Dudosa','Mala');
CREATE TYPE enum_granularidad AS ENUM('HORA','DIA');
CREATE TYPE enum_estado_modelo AS ENUM('Candidato','Seleccionado','En_produccion','Descartado');
CREATE TYPE enum_metrica AS ENUM('precision','recall','f1','auc_roc','exactitud','tasa_falsos_positivos','latencia_ms','tiempo_deteccion_s');
CREATE TYPE enum_conjunto AS ENUM('Entrenamiento','Validacion','Prueba');
CREATE TYPE enum_tipo_regla AS ENUM('Umbral','Tasa_de_cambio','Estadistica','Modelo_IA');
CREATE TYPE enum_estado_anomalia AS ENUM('Nueva','Alertada','Descartada');
CREATE TYPE enum_fuente_seguridad AS ENUM('Autenticacion','API','Base_de_datos','Dispositivo','Nube','Modelo_IA','Red','Otro');
CREATE TYPE enum_agrupar_por AS ENUM('IP','USUARIO','DISPOSITIVO','CLIENTE_API','ACTIVO');
CREATE TYPE enum_fase_playbook AS ENUM('Deteccion','Contencion','Erradicacion','Recuperacion','Lecciones');
CREATE TYPE enum_estado_incidente AS ENUM('Abierto','Contencion','Erradicacion','Recuperacion','Cerrado');
CREATE TYPE enum_tipo_incidente AS ENUM('Ciberseguridad','Falla_operativa','Mixto');
CREATE TYPE enum_tipo_accion AS ENUM('Analisis','Contencion','Aislamiento','Erradicacion','Restauracion','Notificacion','Otro');
CREATE TYPE enum_resultado_accion AS ENUM('Pendiente','Exitosa','Fallida');
CREATE TYPE enum_estado_alerta AS ENUM('Abierta','En_investigacion','Confirmada','Falso_positivo','Cerrada');
CREATE TYPE enum_origen_alerta AS ENUM('Regla','Modelo_IA','Correlacion_SIEM','Manual');
CREATE TYPE enum_categoria_stride AS ENUM('Spoofing','Tampering','Repudiation','Information_disclosure','Denial_of_service','Elevation_of_privilege');
CREATE TYPE enum_tipo_control AS ENUM('Preventivo','Detectivo','Correctivo');
CREATE TYPE enum_estado_control AS ENUM('Propuesto','En_implementacion','Implementado','Probado');
CREATE TYPE enum_eficacia AS ENUM('Baja','Media','Alta');

-- ----------------------------------------------------------------------------
-- 2. FUNCIONES BASE
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_update_last_update() RETURNS TRIGGER AS $$
BEGIN NEW.last_update = CURRENT_TIMESTAMP; RETURN NEW; END;
$$ LANGUAGE plpgsql;

-- ----------------------------------------------------------------------------
-- 3. ESQUEMA DE TABLAS
-- ----------------------------------------------------------------------------
CREATE TABLE tb_logs (
  ID SERIAL PRIMARY KEY,
  table_name VARCHAR(80) NOT NULL,
  table_operation enum_table_operation DEFAULT NULL,
  db_user VARCHAR(80) NOT NULL,
  operation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  operation_description TEXT NOT NULL,
  operation_status BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_logs_tabla_fecha ON tb_logs (table_name, operation_date);

CREATE TABLE tbc_parametros (
  ID SERIAL PRIMARY KEY, clave VARCHAR(80) NOT NULL UNIQUE, valor VARCHAR(255) NOT NULL,
  descripcion VARCHAR(255) DEFAULT NULL, status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_param_upd BEFORE UPDATE ON tbc_parametros FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbc_roles (
  ID SERIAL PRIMARY KEY, code VARCHAR(40) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL,
  description VARCHAR(255), status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_rol_upd BEFORE UPDATE ON tbc_roles FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbc_permisos (
  ID SERIAL PRIMARY KEY, code VARCHAR(60) NOT NULL UNIQUE, modulo VARCHAR(40) NOT NULL,
  description VARCHAR(255), status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_perm_upd BEFORE UPDATE ON tbc_permisos FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbd_roles_permisos (
  rol_id INT NOT NULL REFERENCES tbc_roles(ID) ON DELETE CASCADE,
  permiso_id INT NOT NULL REFERENCES tbc_permisos(ID) ON DELETE CASCADE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (rol_id, permiso_id)
);
CREATE TRIGGER trg_rp_upd BEFORE UPDATE ON tbd_roles_permisos FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tb_users (
  ID SERIAL PRIMARY KEY, email VARCHAR(100) NOT NULL UNIQUE, nick VARCHAR(255) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL, first_name VARCHAR(100), last_name VARCHAR(150), puesto_equipo VARCHAR(100),
  mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE, failed_attempts SMALLINT NOT NULL DEFAULT 0, locked_until TIMESTAMP,
  must_change_password BOOLEAN NOT NULL DEFAULT TRUE, password_changed_at TIMESTAMP,
  last_login TIMESTAMP, last_login_ip VARCHAR(45), status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_usr_upd BEFORE UPDATE ON tb_users FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbd_users_roles (
  user_id INT NOT NULL REFERENCES tb_users(ID) ON DELETE CASCADE,
  rol_id INT NOT NULL REFERENCES tbc_roles(ID) ON DELETE CASCADE,
  assigned_by INT, status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, rol_id)
);
CREATE TRIGGER trg_ur_upd BEFORE UPDATE ON tbd_users_roles FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tb_sesiones (
  ID BIGSERIAL PRIMARY KEY, user_id INT NOT NULL REFERENCES tb_users(ID) ON DELETE CASCADE,
  token_hash CHAR(64) NOT NULL UNIQUE, ip_origen VARCHAR(45), user_agent VARCHAR(255),
  fecha_inicio TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, fecha_expiracion TIMESTAMP NOT NULL,
  fecha_cierre TIMESTAMP, revocada BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE tb_api_clients (
  ID SERIAL PRIMARY KEY, nombre VARCHAR(100) NOT NULL UNIQUE, descripcion VARCHAR(255),
  tipo enum_api_client_tipo NOT NULL, key_prefix VARCHAR(16) NOT NULL UNIQUE, key_hash VARCHAR(255) NOT NULL,
  scopes JSONB, ip_permitidas JSONB, limite_rpm INT NOT NULL DEFAULT 600, fecha_expiracion TIMESTAMP,
  last_used_at TIMESTAMP, owner_user_id INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_api_upd BEFORE UPDATE ON tb_api_clients FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbc_sectores (
  ID SERIAL PRIMARY KEY, code VARCHAR(20) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL,
  description VARCHAR(255), status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_zonas (
  ID SERIAL PRIMARY KEY, name VARCHAR(100) NOT NULL, description VARCHAR(255),
  tipo_zona enum_tipo_zona NOT NULL DEFAULT 'Otro', sup_id_zona INT REFERENCES tbc_zonas(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_tipos_activo (
  ID SERIAL PRIMARY KEY, code VARCHAR(30) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL,
  description VARCHAR(255), sector_id INT NOT NULL REFERENCES tbc_sectores(ID),
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_activos (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(50) NOT NULL UNIQUE, nombre VARCHAR(250) NOT NULL,
  descripcion TEXT, tipo_activo_id INT NOT NULL REFERENCES tbc_tipos_activo(ID),
  zona_id INT REFERENCES tbc_zonas(ID) ON DELETE SET NULL, sup_id_activo INT REFERENCES tb_activos(ID) ON DELETE SET NULL,
  latitud DECIMAL(9,6), longitud DECIMAL(9,6), fecha_instalacion DATE,
  criticidad enum_criticidad_activo NOT NULL DEFAULT 'Media', afecta_seguridad_publica BOOLEAN NOT NULL DEFAULT FALSE,
  ficha_tecnica JSONB, estado_operativo enum_estado_operativo NOT NULL DEFAULT 'Operativo',
  origen_dato enum_origen_dato NOT NULL DEFAULT 'SIMULADO', responsable_user_id INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_act_upd BEFORE UPDATE ON tb_activos FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbd_activos_zonas (
  activo_id INT NOT NULL REFERENCES tb_activos(ID) ON DELETE CASCADE,
  zona_id INT NOT NULL REFERENCES tbc_zonas(ID) ON DELETE CASCADE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (activo_id, zona_id)
);

CREATE TABLE tb_embalses (
  activo_id INT PRIMARY KEY REFERENCES tb_activos(ID) ON DELETE CASCADE,
  namino_msnm DECIMAL(8,2), namo_msnm DECIMAL(8,2), name_msnm DECIMAL(8,2),
  capacidad_total_mm3 DECIMAL(10,3), capacidad_util_mm3 DECIMAL(10,3), tipo_cortina VARCHAR(60),
  altura_cortina_m DECIMAL(6,2), anio_construccion SMALLINT, status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_embalse_niveles CHECK (namino_msnm < namo_msnm AND namo_msnm <= name_msnm)
);

CREATE TABLE tb_unidades_generadoras (
  activo_id INT PRIMARY KEY REFERENCES tb_activos(ID) ON DELETE CASCADE,
  tipo_turbina enum_tipo_turbina NOT NULL DEFAULT 'Otra', capacidad_mw DECIMAL(8,3),
  carga_nominal_m DECIMAL(7,2), caudal_nominal_m3s DECIMAL(8,3), velocidad_nominal_rpm DECIMAL(7,2),
  tension_nominal_kv DECIMAL(6,2), fabricante VARCHAR(100), fecha_puesta_servicio DATE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_ordenes_maniobra (
  ID SERIAL PRIMARY KEY, activo_id INT NOT NULL REFERENCES tb_activos(ID),
  tipo_maniobra enum_tipo_maniobra NOT NULL, descripcion VARCHAR(500) NOT NULL,
  ventana_inicio TIMESTAMP NOT NULL, ventana_fin TIMESTAMP NOT NULL,
  solicitada_por INT REFERENCES tb_users(ID) ON DELETE SET NULL, autorizada_por INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  estado enum_estado_maniobra NOT NULL DEFAULT 'Solicitada', creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_orden_ventana CHECK (ventana_fin > ventana_inicio)
);
CREATE TRIGGER trg_ord_upd BEFORE UPDATE ON tb_ordenes_maniobra FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tbc_tipos_dispositivo (
  ID SERIAL PRIMARY KEY, code VARCHAR(30) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL,
  description VARCHAR(255), status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_dispositivos (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(50) NOT NULL UNIQUE, nombre VARCHAR(200) NOT NULL,
  activo_id INT NOT NULL REFERENCES tb_activos(ID), tipo_dispositivo_id INT NOT NULL REFERENCES tbc_tipos_dispositivo(ID),
  fabricante VARCHAR(100), modelo VARCHAR(100), numero_serie VARCHAR(100), firmware_version VARCHAR(50),
  direccion_ip VARCHAR(45), direccion_mac CHAR(17), protocolo enum_protocolo NOT NULL DEFAULT 'MQTT',
  estado_conexion enum_estado_conexion NOT NULL DEFAULT 'Desconocido', ultima_comunicacion TIMESTAMP,
  fecha_instalacion DATE, origen_dato enum_origen_dato NOT NULL DEFAULT 'SIMULADO',
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER trg_disp_upd BEFORE UPDATE ON tb_dispositivos FOR EACH ROW EXECUTE FUNCTION fn_update_last_update();

CREATE TABLE tb_eventos_operativos (
  ID BIGSERIAL PRIMARY KEY, fecha_evento TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  activo_id INT NOT NULL REFERENCES tb_activos(ID), dispositivo_id INT REFERENCES tb_dispositivos(ID) ON DELETE SET NULL,
  tipo_evento enum_tipo_evento_op NOT NULL, origen_orden enum_origen_orden NOT NULL DEFAULT 'Desconocido',
  user_id INT REFERENCES tb_users(ID) ON DELETE SET NULL, orden_maniobra_id INT REFERENCES tb_ordenes_maniobra(ID) ON DELETE SET NULL,
  valor_anterior VARCHAR(50), valor_nuevo VARCHAR(50), autorizado BOOLEAN, descripcion VARCHAR(500),
  origen_dato enum_origen_dato NOT NULL DEFAULT 'SIMULADO', creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_variables (
  ID SERIAL PRIMARY KEY, code VARCHAR(40) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL,
  unidad VARCHAR(20) NOT NULL, sector_id INT REFERENCES tbc_sectores(ID) ON DELETE SET NULL,
  tipo_dato enum_tipo_dato NOT NULL DEFAULT 'Analogica', descripcion VARCHAR(255),
  min_valido DECIMAL(14,4) NOT NULL, max_valido DECIMAL(14,4) NOT NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbd_dispositivos_variables (
  dispositivo_id INT NOT NULL REFERENCES tb_dispositivos(ID) ON DELETE CASCADE,
  variable_id INT NOT NULL REFERENCES tbc_variables(ID) ON DELETE CASCADE,
  frecuencia_muestreo_s INT NOT NULL DEFAULT 60, umbral_min DECIMAL(14,4), umbral_max DECIMAL(14,4),
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (dispositivo_id, variable_id)
);

CREATE TABLE tb_escenarios (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(40) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  tipo enum_tipo_escenario NOT NULL, tecnica_ataque VARCHAR(120), tecnica_mitre VARCHAR(20),
  sector_id INT REFERENCES tbc_sectores(ID) ON DELETE SET NULL, parametros JSONB, duracion_min INT,
  creado_por INT REFERENCES tb_users(ID) ON DELETE SET NULL, status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_datasets (
  ID SERIAL PRIMARY KEY, nombre VARCHAR(150) NOT NULL, version VARCHAR(20) NOT NULL,
  origen enum_origen_dato NOT NULL DEFAULT 'SIMULADO', licencia VARCHAR(120), descripcion TEXT,
  num_registros BIGINT, fecha_inicio_datos TIMESTAMP, fecha_fin_datos TIMESTAMP,
  uri_almacenamiento VARCHAR(500), hash_sha256 CHAR(64), creado_por INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE (nombre, version)
);

CREATE TABLE tb_ingesta_lotes (
  ID BIGSERIAL PRIMARY KEY, api_client_id INT REFERENCES tb_api_clients(ID) ON DELETE SET NULL,
  fecha_recepcion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, ip_origen VARCHAR(45),
  registros_recibidos INT NOT NULL DEFAULT 0, registros_aceptados INT NOT NULL DEFAULT 0,
  registros_rechazados INT NOT NULL DEFAULT 0, estado enum_estado_lote NOT NULL DEFAULT 'Procesando', detalle_errores JSONB
);

CREATE TABLE tb_lecturas (
  ID BIGSERIAL PRIMARY KEY, dispositivo_id INT NOT NULL, variable_id INT NOT NULL,
  fecha_lectura TIMESTAMP NOT NULL, valor DECIMAL(14,4) NOT NULL, calidad enum_calidad NOT NULL DEFAULT 'Buena',
  origen_dato enum_origen_dato NOT NULL DEFAULT 'SIMULADO', escenario_id INT REFERENCES tb_escenarios(ID) ON DELETE SET NULL,
  dataset_id INT REFERENCES tb_datasets(ID) ON DELETE SET NULL, lote_id BIGINT REFERENCES tb_ingesta_lotes(ID) ON DELETE SET NULL,
  etiqueta_anomalia BOOLEAN, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (dispositivo_id, variable_id, fecha_lectura),
  FOREIGN KEY (dispositivo_id, variable_id) REFERENCES tbd_dispositivos_variables(dispositivo_id, variable_id) ON UPDATE CASCADE
);

CREATE TABLE tb_lecturas_agregadas (
  ID BIGSERIAL PRIMARY KEY, dispositivo_id INT NOT NULL REFERENCES tb_dispositivos(ID) ON DELETE CASCADE,
  variable_id INT NOT NULL REFERENCES tbc_variables(ID) ON DELETE CASCADE, granularidad enum_granularidad NOT NULL,
  ventana_inicio TIMESTAMP NOT NULL, valor_min DECIMAL(14,4), valor_max DECIMAL(14,4), valor_prom DECIMAL(14,4),
  desviacion DECIMAL(14,4), num_lecturas INT NOT NULL DEFAULT 0, num_malas INT NOT NULL DEFAULT 0,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (dispositivo_id, variable_id, granularidad, ventana_inicio)
);

CREATE TABLE tb_modelos_ml (
  ID SERIAL PRIMARY KEY, nombre VARCHAR(100) NOT NULL, algoritmo VARCHAR(60) NOT NULL, version VARCHAR(20) NOT NULL,
  sector_id INT REFERENCES tbc_sectores(ID) ON DELETE SET NULL, descripcion TEXT, hiperparametros JSONB,
  caracteristicas JSONB, dataset_entrenamiento_id INT REFERENCES tb_datasets(ID) ON DELETE SET NULL,
  fecha_entrenamiento TIMESTAMP, ruta_artefacto VARCHAR(500), hash_artefacto CHAR(64),
  estado enum_estado_modelo NOT NULL DEFAULT 'Candidato', motivo_decision TEXT,
  entrenado_por INT REFERENCES tb_users(ID) ON DELETE SET NULL, status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (nombre, version)
);

CREATE TABLE tb_modelos_metricas (
  ID SERIAL PRIMARY KEY, modelo_id INT NOT NULL REFERENCES tb_modelos_ml(ID) ON DELETE CASCADE,
  metrica enum_metrica NOT NULL, valor DECIMAL(12,6) NOT NULL, conjunto enum_conjunto NOT NULL DEFAULT 'Prueba',
  escenario_id INT REFERENCES tb_escenarios(ID) ON DELETE SET NULL, fecha_evaluacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  notas VARCHAR(255)
);

CREATE TABLE tb_reglas_deteccion (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(40) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  tipo enum_tipo_regla NOT NULL, variable_id INT REFERENCES tbc_variables(ID) ON DELETE SET NULL,
  tipo_activo_id INT REFERENCES tbc_tipos_activo(ID) ON DELETE SET NULL, modelo_id INT REFERENCES tb_modelos_ml(ID) ON DELETE SET NULL,
  condicion JSONB, severidad enum_criticidad NOT NULL DEFAULT 'Media', ventana_s INT,
  habilitada BOOLEAN NOT NULL DEFAULT TRUE, creado_por INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_anomalias (
  ID BIGSERIAL PRIMARY KEY, modelo_id INT REFERENCES tb_modelos_ml(ID) ON DELETE SET NULL,
  regla_id INT REFERENCES tb_reglas_deteccion(ID) ON DELETE SET NULL, activo_id INT REFERENCES tb_activos(ID) ON DELETE SET NULL,
  dispositivo_id INT REFERENCES tb_dispositivos(ID) ON DELETE SET NULL, variable_id INT REFERENCES tbc_variables(ID) ON DELETE SET NULL,
  ventana_inicio TIMESTAMP NOT NULL, ventana_fin TIMESTAMP NOT NULL, puntaje DECIMAL(10,6) NOT NULL,
  umbral DECIMAL(10,6), severidad enum_criticidad NOT NULL DEFAULT 'Media', descripcion VARCHAR(500),
  estado enum_estado_anomalia NOT NULL DEFAULT 'Nueva', origen_dato enum_origen_dato NOT NULL DEFAULT 'SIMULADO',
  fecha_deteccion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_eventos_seguridad (
  ID BIGSERIAL PRIMARY KEY, fecha_evento TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fuente enum_fuente_seguridad NOT NULL, tipo_evento VARCHAR(60) NOT NULL, severidad enum_criticidad NOT NULL DEFAULT 'Informativa',
  ip_origen VARCHAR(45), ip_destino VARCHAR(45), user_id INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  api_client_id INT REFERENCES tb_api_clients(ID) ON DELETE SET NULL, dispositivo_id INT REFERENCES tb_dispositivos(ID) ON DELETE SET NULL,
  activo_id INT REFERENCES tb_activos(ID) ON DELETE SET NULL, tecnica_mitre VARCHAR(20), descripcion VARCHAR(500),
  detalle JSONB, correlacionado BOOLEAN NOT NULL DEFAULT FALSE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_reglas_correlacion (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(40) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  tipo_evento VARCHAR(60) NOT NULL, agrupar_por enum_agrupar_por NOT NULL DEFAULT 'IP',
  umbral_eventos INT NOT NULL DEFAULT 5, ventana_s INT NOT NULL DEFAULT 300, severidad enum_criticidad NOT NULL DEFAULT 'Alta',
  tecnica_mitre VARCHAR(20), habilitada BOOLEAN NOT NULL DEFAULT TRUE, creado_por INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_playbooks (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(30) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  tipo_incidente enum_tipo_incidente NOT NULL DEFAULT 'Ciberseguridad', severidad_minima enum_criticidad NOT NULL DEFAULT 'Media',
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbd_playbooks_pasos (
  ID SERIAL PRIMARY KEY, playbook_id INT NOT NULL REFERENCES tbc_playbooks(ID) ON DELETE CASCADE,
  orden SMALLINT NOT NULL, titulo VARCHAR(150) NOT NULL, descripcion TEXT, fase enum_fase_playbook NOT NULL,
  rol_responsable_id INT REFERENCES tbc_roles(ID) ON DELETE SET NULL, es_automatizable BOOLEAN NOT NULL DEFAULT FALSE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE (playbook_id, orden)
);

CREATE TABLE tb_incidentes (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(50) NOT NULL UNIQUE, tipo_incidente enum_tipo_incidente NOT NULL DEFAULT 'Ciberseguridad',
  titulo VARCHAR(200) NOT NULL, descripcion TEXT, severidad enum_criticidad NOT NULL DEFAULT 'Media',
  estado enum_estado_incidente NOT NULL DEFAULT 'Abierto', playbook_id INT REFERENCES tbc_playbooks(ID) ON DELETE SET NULL,
  responsable_id INT REFERENCES tb_users(ID) ON DELETE SET NULL, fecha_deteccion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_contencion TIMESTAMP, fecha_cierre TIMESTAMP, impacto TEXT, causa_raiz TEXT, lecciones_aprendidas TEXT,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbd_incidentes_activos (
  incidente_id INT NOT NULL REFERENCES tb_incidentes(ID) ON DELETE CASCADE,
  activo_id INT NOT NULL REFERENCES tb_activos(ID) ON DELETE CASCADE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (incidente_id, activo_id)
);

CREATE TABLE tb_incidentes_acciones (
  ID SERIAL PRIMARY KEY, incidente_id INT NOT NULL REFERENCES tb_incidentes(ID) ON DELETE CASCADE,
  playbook_paso_id INT REFERENCES tbd_playbooks_pasos(ID) ON DELETE SET NULL,
  tipo_accion enum_tipo_accion NOT NULL, descripcion TEXT NOT NULL, ejecutada_por INT REFERENCES tb_users(ID) ON DELETE SET NULL,
  fecha_accion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, resultado enum_resultado_accion NOT NULL DEFAULT 'Pendiente'
);

CREATE TABLE tb_alertas (
  ID BIGSERIAL PRIMARY KEY, origen enum_origen_alerta NOT NULL, regla_id INT REFERENCES tb_reglas_deteccion(ID) ON DELETE SET NULL,
  anomalia_id BIGINT REFERENCES tb_anomalias(ID) ON DELETE SET NULL, regla_correlacion_id INT REFERENCES tb_reglas_correlacion(ID) ON DELETE SET NULL,
  activo_id INT REFERENCES tb_activos(ID) ON DELETE SET NULL, dispositivo_id INT REFERENCES tb_dispositivos(ID) ON DELETE SET NULL,
  variable_id INT REFERENCES tbc_variables(ID) ON DELETE SET NULL, severidad enum_criticidad NOT NULL DEFAULT 'Media',
  titulo VARCHAR(200) NOT NULL, descripcion TEXT, estado enum_estado_alerta NOT NULL DEFAULT 'Abierta',
  asignado_a INT REFERENCES tb_users(ID) ON DELETE SET NULL, incidente_id INT REFERENCES tb_incidentes(ID) ON DELETE SET NULL,
  fecha_alerta TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, fecha_primera_respuesta TIMESTAMP,
  fecha_cierre TIMESTAMP, resolucion TEXT, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbd_alertas_eventos (
  alerta_id BIGINT NOT NULL REFERENCES tb_alertas(ID) ON DELETE CASCADE,
  evento_id BIGINT NOT NULL REFERENCES tb_eventos_seguridad(ID) ON DELETE CASCADE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (alerta_id, evento_id)
);

CREATE TABLE tb_alertas_historial (
  ID BIGSERIAL PRIMARY KEY, alerta_id BIGINT NOT NULL REFERENCES tb_alertas(ID) ON DELETE CASCADE,
  estado_anterior enum_estado_alerta, estado_nuevo enum_estado_alerta NOT NULL, cambiado_por VARCHAR(80) NOT NULL,
  fecha_cambio TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tb_alertas_comentarios (
  ID BIGSERIAL PRIMARY KEY, alerta_id BIGINT NOT NULL REFERENCES tb_alertas(ID) ON DELETE CASCADE,
  user_id INT REFERENCES tb_users(ID) ON DELETE SET NULL, comentario TEXT NOT NULL,
  fecha_comentario TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_amenazas (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(20) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  categoria_stride enum_categoria_stride NOT NULL, tecnica_mitre VARCHAR(20), sector_id INT REFERENCES tbc_sectores(ID) ON DELETE SET NULL,
  probabilidad enum_eficacia NOT NULL DEFAULT 'Media', impacto enum_eficacia NOT NULL DEFAULT 'Media',
  nivel_riesgo VARCHAR(5) GENERATED ALWAYS AS (
      CASE WHEN array_position(ARRAY['Baja','Media','Alta']::enum_eficacia[], probabilidad) * array_position(ARRAY['Baja','Media','Alta']::enum_eficacia[], impacto) >= 6 THEN 'Alto'
           WHEN array_position(ARRAY['Baja','Media','Alta']::enum_eficacia[], probabilidad) * array_position(ARRAY['Baja','Media','Alta']::enum_eficacia[], impacto) >= 3 THEN 'Medio'
           ELSE 'Bajo' END) STORED,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbc_controles (
  ID SERIAL PRIMARY KEY, codigo VARCHAR(20) NOT NULL UNIQUE, nombre VARCHAR(150) NOT NULL, descripcion TEXT,
  tipo enum_tipo_control NOT NULL, norma_referencia VARCHAR(120), estado_implementacion enum_estado_control NOT NULL DEFAULT 'Propuesto',
  responsable_id INT REFERENCES tb_users(ID) ON DELETE SET NULL, fecha_ultima_prueba DATE,
  status BOOLEAN NOT NULL DEFAULT TRUE, creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tbd_amenazas_controles (
  amenaza_id INT NOT NULL REFERENCES tbc_amenazas(ID) ON DELETE CASCADE,
  control_id INT NOT NULL REFERENCES tbc_controles(ID) ON DELETE CASCADE,
  eficacia enum_eficacia NOT NULL DEFAULT 'Media', status BOOLEAN NOT NULL DEFAULT TRUE,
  creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (amenaza_id, control_id)
);

-- ----------------------------------------------------------------------------
-- 4. PROCEDIMIENTOS ALMACENADOS (PL/pgSQL)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_log(p_tabla VARCHAR, p_op enum_table_operation, p_desc TEXT, p_ok BOOLEAN)
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO tb_logs (table_name, table_operation, db_user, operation_description, operation_status)
  VALUES (p_tabla, p_op, current_user, p_desc, p_ok);
END;
$$;

CREATE OR REPLACE PROCEDURE sp_registrar_evento_seguridad(
  p_fuente enum_fuente_seguridad, p_tipo VARCHAR, p_severidad enum_criticidad, p_ip_origen VARCHAR, p_ip_destino VARCHAR,
  p_user_id INT, p_api_client_id INT, p_dispositivo_id INT, p_activo_id INT, p_tecnica VARCHAR, p_descripcion VARCHAR, p_detalle JSONB)
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO tb_eventos_seguridad
    (fuente, tipo_evento, severidad, ip_origen, ip_destino, user_id, api_client_id, dispositivo_id, activo_id, tecnica_mitre, descripcion, detalle)
  VALUES
    (p_fuente, p_tipo, COALESCE(p_severidad, 'Informativa'), p_ip_origen, p_ip_destino, p_user_id, p_api_client_id, p_dispositivo_id, p_activo_id, p_tecnica, p_descripcion, p_detalle);
END;
$$;

-- Funciones y Triggers de Auditoria y Lógica adaptados
CREATE OR REPLACE FUNCTION trg_fn_tb_users() RETURNS TRIGGER AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    CALL sp_log('tb_users', 'Create', 'Usuario creado. ID=' || NEW.ID || ', nick=' || NEW.nick, TRUE);
  ELSIF TG_OP = 'UPDATE' THEN
    IF OLD.email <> NEW.email OR OLD.status <> NEW.status OR OLD.mfa_enabled <> NEW.mfa_enabled THEN
      CALL sp_log('tb_users', 'Update', 'Usuario actualizado. ID=' || NEW.ID, CASE WHEN OLD.mfa_enabled=TRUE AND NEW.mfa_enabled=FALSE THEN FALSE ELSE TRUE END);
    END IF;
  ELSIF TG_OP = 'DELETE' THEN
    CALL sp_log('tb_users', 'Delete', 'Usuario eliminado. ID=' || OLD.ID, FALSE);
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_users AFTER INSERT OR UPDATE OR DELETE ON tb_users FOR EACH ROW EXECUTE FUNCTION trg_fn_tb_users();

-- ----------------------------------------------------------------------------
-- 5. ROLES Y ACCESOS (02)
-- ----------------------------------------------------------------------------
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_solo_lectura') THEN CREATE ROLE rol_solo_lectura; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_pm') THEN CREATE ROLE rol_pm; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_arquitecto') THEN CREATE ROLE rol_arquitecto; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_integracion_api') THEN CREATE ROLE rol_integracion_api; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_analista_datos') THEN CREATE ROLE rol_analista_datos; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_cientifico_datos') THEN CREATE ROLE rol_cientifico_datos; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_ciberseguridad') THEN CREATE ROLE rol_ciberseguridad; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_servicio_api') THEN CREATE ROLE rol_servicio_api; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rol_servicio_deteccion') THEN CREATE ROLE rol_servicio_deteccion; END IF;

  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'diego') THEN CREATE ROLE diego WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Diego' VALID UNTIL 'infinity'; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'jonathan') THEN CREATE ROLE jonathan WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Jonathan' VALID UNTIL 'infinity'; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'marianna') THEN CREATE ROLE marianna WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Marianna' VALID UNTIL 'infinity'; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'oliver') THEN CREATE ROLE oliver WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Oliver' VALID UNTIL 'infinity'; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'josue') THEN CREATE ROLE josue WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Josue' VALID UNTIL 'infinity'; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'jeysi') THEN CREATE ROLE jeysi WITH LOGIN PASSWORD 'Cambiar_Ya#2026-Jeysi' VALID UNTIL 'infinity'; END IF;

  GRANT rol_pm TO diego;
  GRANT rol_arquitecto TO jonathan;
  GRANT rol_integracion_api TO marianna;
  GRANT rol_analista_datos TO oliver;
  GRANT rol_cientifico_datos TO josue;
  GRANT rol_ciberseguridad TO jeysi;
END
$$;

-- ----------------------------------------------------------------------------
-- 6. DATOS BASE Y DEMO (03)
-- ----------------------------------------------------------------------------
INSERT INTO tbc_parametros (clave, valor, descripcion) VALUES
('max_intentos_login', '5', 'Intentos fallidos antes de bloquear'),
('bloqueo_minutos', '15', 'Minutos de bloqueo'),
('umbral_sin_comunicacion_min', '15', 'Minutos sin lecturas');

INSERT INTO tbc_roles (code, name, description) VALUES
('ADMIN', 'Administrador', 'Total'),
('PM', 'Product Manager', 'PM'),
('ARQ_NUBE', 'Arquitecto en la nube', 'Infra'),
('INT_API', 'Ing. Integracion', 'API'),
('OPERADOR', 'Operador de central', 'Control'),
('JEFE_OPERACION', 'Jefe de operacion', 'Mando');

INSERT INTO tb_users (email, nick, password, first_name, last_name, puesto_equipo) VALUES
('diego.garrido@ejemplo.com', 'diego', 'HASH', 'Diego', 'Garrido', 'PM'),
('jonathan@ejemplo.com', 'jonathan', 'HASH', 'Jonathan', 'Leal', 'Arq'),
('marianna@ejemplo.com', 'marianna', 'HASH', 'Marianna', 'G', 'API'),
('oliver@ejemplo.com', 'oliver', 'HASH', 'Oliver', 'S', 'Datos'),
('josue@ejemplo.com', 'josue', 'HASH', 'Josue', 'O', 'IA'),
('jeysi@ejemplo.com', 'jeysi', 'HASH', 'Jeysi', 'L', 'Cyber'),
('operador1@ejemplo.com', 'operador1', 'HASH', 'Operador', 'Demo', 'Operador de central'),
('jefe.turno1@ejemplo.com', 'jefe_turno1', 'HASH', 'Jefe', 'Demo', 'Jefe de operacion');

INSERT INTO tbc_sectores (code, name) VALUES ('AGUA', 'Recurso hidrico'), ('ENERGIA', 'Energia electrica');
INSERT INTO tbc_zonas (ID, name, tipo_zona) VALUES (1, 'Sierra Norte', 'Region'), (2, 'Necaxa', 'Localidad');
SELECT setval('tbc_zonas_id_seq', 2);

INSERT INTO tbc_tipos_activo (code, name, sector_id) VALUES 
('CENTRAL', 'Central hidro', (SELECT ID FROM tbc_sectores WHERE code='ENERGIA')),
('EMBALSE', 'Embalse', (SELECT ID FROM tbc_sectores WHERE code='AGUA')),
('COMPUERTA', 'Compuerta', (SELECT ID FROM tbc_sectores WHERE code='AGUA')),
('UNIDAD_GEN', 'Unidad Generadora', (SELECT ID FROM tbc_sectores WHERE code='ENERGIA'));

INSERT INTO tb_activos (codigo, nombre, tipo_activo_id, zona_id, criticidad) VALUES 
('NEC-CH-01', 'Central hidro', (SELECT ID FROM tbc_tipos_activo WHERE code='CENTRAL'), 2, 'Critica'),
('NEC-EMB-01', 'Embalse principal', (SELECT ID FROM tbc_tipos_activo WHERE code='EMBALSE'), 2, 'Critica'),
('NEC-UG-01', 'Unidad 1', (SELECT ID FROM tbc_tipos_activo WHERE code='UNIDAD_GEN'), 2, 'Alta');

-- (Nota: Para un entorno de producción, las configuraciones de playbooks y de triggers adicionales 
-- de MySQL deben incluirse bajo la misma lógica de PL/pgSQL descrita arriba).
