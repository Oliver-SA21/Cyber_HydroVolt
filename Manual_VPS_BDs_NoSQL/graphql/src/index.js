const { ApolloServer } = require("@apollo/server");
const { startStandaloneServer } = require("@apollo/server/standalone");
const { MongoClient, ObjectId, Int32 } = require("mongodb");

const MONGO_URI = process.env.MONGO_URI;
const PORT = parseInt(process.env.PORT || "4000", 10);

const typeDefs = `#graphql
  type Direccion {
    id: ID!
    pg_user_id: Int!
    alias: String!
    calle: String!
    numero_ext: String
    colonia: String
    ciudad: String!
    estado: String!
    codigo_postal: String!
    pais: String!
    es_principal: Boolean!
    fecha_registro: String
  }

  type Resena {
    id: ID!
    pg_product_id: Int!
    pg_user_id: Int!
    calificacion: Int!
    titulo: String!
    comentario: String!
    verificado: Boolean!
    estado: String!
    fecha_creacion: String
  }

  type EventoEnvio {
    ubicacion: String!
    descripcion: String!
    fecha: String
  }

  type Envio {
    id: ID!
    numero_guia: String!
    pg_user_id: Int!
    pg_product_id: Int!
    paqueteria: String!
    estatus_actual: String!
    historial_eventos: [EventoEnvio!]!
    fecha_estimada: String
  }

  type LogAuditoria {
    id: ID!
    fecha_hora: String
    operacion: String!
    usuario: String!
    rol: String!
    coleccion: String!
    documento_id: String!
    descripcion: String!
    estado: String!
  }

  type ResumenCalificacion {
    pg_product_id: Int!
    total_resenas: Int!
    promedio_calificacion: Float!
  }

  type Query {
    direcciones(pg_user_id: Int): [Direccion!]!
    resenas(pg_product_id: Int): [Resena!]!
    envios(estatus_actual: String): [Envio!]!
    envioPorGuia(numero_guia: String!): Envio
    logs(limite: Int): [LogAuditoria!]!
    resumenCalificaciones: [ResumenCalificacion!]!
  }

  type Mutation {
    crearDireccion(
      pg_user_id: Int!
      alias: String!
      calle: String!
      numero_ext: String
      colonia: String
      ciudad: String!
      estado: String!
      codigo_postal: String!
      pais: String!
      es_principal: Boolean!
    ): Direccion!

    crearResena(
      pg_product_id: Int!
      pg_user_id: Int!
      calificacion: Int!
      titulo: String!
      comentario: String!
    ): Resena!

    actualizarEstatusEnvio(
      numero_guia: String!
      estatus_actual: String!
      ubicacion: String!
      descripcion: String!
    ): Envio!

    eliminarDireccion(id: ID!): Boolean!
  }
`;

async function start() {
  const client = new MongoClient(MONGO_URI);
  await client.connect();
  const db = client.db("db_ecommerce_nosql");

  const registrarLog = async (operacion, coleccion, documento_id, descripcion, datos_anteriores = null, datos_posteriores = null) => {
    await db.collection("col_logs").insertOne({
      fecha_hora: new Date(),
      operacion,
      usuario: "usr_api_graphql",
      rol: "admin",
      ip: "graphql-container",
      coleccion,
      documento_id: String(documento_id),
      descripcion,
      datos_anteriores,
      datos_posteriores,
      estado: "EXITOSO"
    });
  };

  const resolvers = {
    Query: {
      direcciones: async (_, { pg_user_id }) => {
        const filter = pg_user_id ? { pg_user_id } : {};
        const docs = await db.collection("col_users_adress").find(filter).toArray();
        return docs.map(d => ({ ...d, id: d._id.toString(), fecha_registro: d.fecha_registro?.toISOString() }));
      },
      resenas: async (_, { pg_product_id }) => {
        const filter = pg_product_id ? { pg_product_id } : {};
        const docs = await db.collection("col_products_reviews").find(filter).toArray();
        return docs.map(d => ({ ...d, id: d._id.toString(), fecha_creacion: d.fecha_creacion?.toISOString() }));
      },
      envios: async (_, { estatus_actual }) => {
        const filter = estatus_actual ? { estatus_actual } : {};
        const docs = await db.collection("col_shipment_tracking").find(filter).toArray();
        return docs.map(d => ({
          ...d,
          id: d._id.toString(),
          fecha_estimada: d.fecha_estimada?.toISOString(),
          historial_eventos: d.historial_eventos.map(e => ({ ...e, fecha: e.fecha?.toISOString() }))
        }));
      },
      envioPorGuia: async (_, { numero_guia }) => {
        const d = await db.collection("col_shipment_tracking").findOne({ numero_guia });
        if (!d) return null;
        return {
          ...d,
          id: d._id.toString(),
          fecha_estimada: d.fecha_estimada?.toISOString(),
          historial_eventos: d.historial_eventos.map(e => ({ ...e, fecha: e.fecha?.toISOString() }))
        };
      },
      logs: async (_, { limite = 20 }) => {
        const docs = await db.collection("col_logs").find().sort({ fecha_hora: -1 }).limit(limite).toArray();
        return docs.map(d => ({ ...d, id: d._id.toString(), fecha_hora: d.fecha_hora?.toISOString() }));
      },
      resumenCalificaciones: async () => {
        const docs = await db.collection("vw_resumen_calificaciones_productos").find().toArray();
        return docs.map(d => ({
          pg_product_id: d._id,
          total_resenas: d.total_resenas,
          promedio_calificacion: d.promedio_calificacion
        }));
      }
    },
    Mutation: {
      crearDireccion: async (_, args) => {
        const doc = {
          pg_user_id: new Int32(args.pg_user_id),
          alias: args.alias,
          calle: args.calle,
          numero_ext: args.numero_ext || "S/N",
          colonia: args.colonia || "Centro",
          ciudad: args.ciudad,
          estado: args.estado,
          codigo_postal: args.codigo_postal,
          pais: args.pais,
          es_principal: args.es_principal,
          fecha_registro: new Date()
        };
        const res = await db.collection("col_users_adress").insertOne(doc);
        await registrarLog("CREATE", "col_users_adress", res.insertedId, `Dirección creada vía GraphQL: ${args.alias}`, null, { alias: args.alias, pg_user_id: args.pg_user_id });
        return { ...doc, id: res.insertedId.toString(), pg_user_id: args.pg_user_id, fecha_registro: doc.fecha_registro.toISOString() };
      },
      crearResena: async (_, args) => {
        const doc = {
          pg_product_id: new Int32(args.pg_product_id),
          pg_user_id: new Int32(args.pg_user_id),
          calificacion: new Int32(args.calificacion),
          titulo: args.titulo,
          comentario: args.comentario,
          verificado: true,
          estado: "publicado",
          fecha_creacion: new Date()
        };
        const res = await db.collection("col_products_reviews").insertOne(doc);
        await registrarLog("CREATE", "col_products_reviews", res.insertedId, `Reseña creada vía GraphQL para activo ${args.pg_product_id}`, null, { titulo: args.titulo });
        return { ...doc, id: res.insertedId.toString(), pg_product_id: args.pg_product_id, pg_user_id: args.pg_user_id, calificacion: args.calificacion, fecha_creacion: doc.fecha_creacion.toISOString() };
      },
      actualizarEstatusEnvio: async (_, { numero_guia, estatus_actual, ubicacion, descripcion }) => {
        const col = db.collection("col_shipment_tracking");
        const previo = await col.findOne({ numero_guia });
        if (!previo) throw new Error("Guía no encontrada");
        const nuevoEvento = { ubicacion, descripcion, fecha: new Date() };
        await col.updateOne(
          { numero_guia },
          { $set: { estatus_actual }, $push: { historial_eventos: nuevoEvento } }
        );
        const actualizado = await col.findOne({ numero_guia });
        await registrarLog("UPDATE", "col_shipment_tracking", actualizado._id, `Estatus de guía ${numero_guia} actualizado`, { estatus: previo.estatus_actual }, { estatus: estatus_actual });
        return {
          ...actualizado,
          id: actualizado._id.toString(),
          fecha_estimada: actualizado.fecha_estimada?.toISOString(),
          historial_eventos: actualizado.historial_eventos.map(e => ({ ...e, fecha: e.fecha?.toISOString() }))
        };
      },
      eliminarDireccion: async (_, { id }) => {
        const col = db.collection("col_users_adress");
        const objId = new ObjectId(id);
        const previo = await col.findOne({ _id: objId });
        if (!previo) return false;
        await col.deleteOne({ _id: objId });
        await registrarLog("DELETE", "col_users_adress", id, "Dirección eliminada vía GraphQL", { alias: previo.alias }, null);
        return true;
      }
    }
  };

  const server = new ApolloServer({ typeDefs, resolvers, introspection: true });
  const { url } = await startStandaloneServer(server, { listen: { port: PORT, host: "0.0.0.0" } });
  console.log(`API GraphQL lista en ${url}`);
}

start().catch(err => {
  console.error("Error iniciando GraphQL:", err);
  process.exit(1);
});
