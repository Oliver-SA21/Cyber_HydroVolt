db = db.getSiblingDB("db_ecommerce_nosql");

db.createCollection("col_users_adress", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["pg_user_id", "alias", "calle", "ciudad", "estado", "codigo_postal", "pais", "es_principal", "fecha_registro"],
      properties: {
        pg_user_id: { bsonType: "int", minimum: 1 },
        alias: { bsonType: "string", minLength: 2, maxLength: 50 },
        calle: { bsonType: "string", minLength: 3 },
        numero_ext: { bsonType: "string" },
        colonia: { bsonType: "string" },
        ciudad: { bsonType: "string", minLength: 2 },
        estado: { bsonType: "string", minLength: 2 },
        codigo_postal: { bsonType: "string", pattern: "^[0-9]{5}$" },
        pais: { bsonType: "string" },
        es_principal: { bsonType: "bool" },
        fecha_registro: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

db.createCollection("col_products_reviews", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["pg_product_id", "pg_user_id", "calificacion", "titulo", "comentario", "verificado", "estado", "fecha_creacion"],
      properties: {
        pg_product_id: { bsonType: "int", minimum: 1 },
        pg_user_id: { bsonType: "int", minimum: 1 },
        calificacion: { bsonType: "int", minimum: 1, maximum: 5 },
        titulo: { bsonType: "string", minLength: 3, maxLength: 100 },
        comentario: { bsonType: "string", minLength: 5 },
        verificado: { bsonType: "bool" },
        estado: { enum: ["publicado", "en_revision", "oculto"] },
        fecha_creacion: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

db.createCollection("col_shipment_tracking", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["numero_guia", "pg_user_id", "pg_product_id", "paqueteria", "estatus_actual", "historial_eventos", "fecha_estimada"],
      properties: {
        numero_guia: { bsonType: "string", pattern: "^CHV-[0-9]{6}$" },
        pg_user_id: { bsonType: "int", minimum: 1 },
        pg_product_id: { bsonType: "int", minimum: 1 },
        paqueteria: { enum: ["DHL", "FedEx", "Estafeta", "Logistica_Interna"] },
        estatus_actual: { enum: ["preparando", "en_transito", "en_reparto", "entregado", "incidencia"] },
        historial_eventos: {
          bsonType: "array",
          minItems: 1,
          items: {
            bsonType: "object",
            required: ["ubicacion", "descripcion", "fecha"],
            properties: {
              ubicacion: { bsonType: "string" },
              descripcion: { bsonType: "string" },
              fecha: { bsonType: "date" }
            }
          }
        },
        fecha_estimada: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

db.createCollection("col_logs", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["fecha_hora", "operacion", "usuario", "rol", "ip", "coleccion", "documento_id", "descripcion", "estado"],
      properties: {
        fecha_hora: { bsonType: "date" },
        operacion: { enum: ["CREATE", "READ", "UPDATE", "DELETE", "AUTH_DENIED"] },
        usuario: { bsonType: "string" },
        rol: { bsonType: "string" },
        ip: { bsonType: "string" },
        coleccion: { bsonType: "string" },
        documento_id: { bsonType: "string" },
        descripcion: { bsonType: "string" },
        datos_anteriores: { bsonType: ["object", "null"] },
        datos_posteriores: { bsonType: ["object", "null"] },
        estado: { enum: ["EXITOSO", "DENEGADO", "ERROR"] }
      }
    }
  }
});

printjson(db.getCollectionNames());
