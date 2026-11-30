
db = db.getSiblingDB('eventify_db');


// -----------------------------------------------------------------------------
// 1. Esquemas JSON para las cuatro colecciones
// -----------------------------------------------------------------------------

const esquemaUsuarios = {
  bsonType: "object",
  required: ["_id", "nombre", "apellido", "rut", "digito_verificador", "correo", "rol", "fecha_nacimiento", "activo", "fecha_registro"],
  properties: {
    _id: { bsonType: "objectId", description: "Identificador único del usuario." },
    nombre: { bsonType: "string", minLength: 1 },
    apellido: { bsonType: "string", minLength: 1 },
    rut: { bsonType: "string", pattern: "^[0-9]{7,8}$", description: "Cuerpo del RUT, sin puntos ni guion." },
    digito_verificador: { bsonType: "string", pattern: "^[0-9K]$", description: "Dígito verificador separado." },
    correo: { bsonType: "string", pattern: "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$" },
    rol: { bsonType: "string", enum: ["cliente", "administrador"] },
    fecha_nacimiento: { bsonType: "date" },
    activo: { bsonType: "bool" },
    fecha_registro: { bsonType: "date" },
    nombre_busqueda: { bsonType: "string" },
    apellido_busqueda: { bsonType: "string" },
    nombre_completo_busqueda: { bsonType: "string" },
    correo_busqueda: { bsonType: "string" },
    rut_busqueda: { bsonType: "string" }
  }
};

const esquemaEventos = {
  bsonType: "object",
  required: ["_id", "nombre", "descripcion", "categoria", "fecha_evento", "fecha_fin_venta", "ubicacion", "tickets_disponibles", "activo", "organizador"],
  properties: {
    _id: { bsonType: "objectId" },
    nombre: { bsonType: "string", minLength: 1 },
    descripcion: { bsonType: "string", minLength: 1 },
    categoria: { bsonType: "string", enum: ["concierto", "festival", "teatro", "conferencia"] },
    fecha_evento: { bsonType: "date" },
    fecha_fin_venta: { bsonType: "date" },
    ubicacion: {
      bsonType: "object",
      required: ["calle", "ciudad", "region", "capacidad"],
      properties: {
        calle: { bsonType: "string", minLength: 1 },
        ciudad: { bsonType: "string", minLength: 1 },
        region: { bsonType: "string", minLength: 1 },
        coordenadas: {
          bsonType: ["object", "null"],
          required: ["lat", "lon"],
          properties: {
            lat: { bsonType: ["double", "int", "long", "decimal"], minimum: -90, maximum: 90 },
            lon: { bsonType: ["double", "int", "long", "decimal"], minimum: -180, maximum: 180 }
          }
        },
        capacidad: { bsonType: ["int", "long"], minimum: 1 }
      }
    },
    tickets_disponibles: {
      bsonType: "array",
      minItems: 1,
      items: {
        bsonType: "object",
        required: ["tipo", "precio", "stock_inicial", "stock_disponible", "es_vip"],
        properties: {
          tipo: { bsonType: "string", minLength: 1 },
          precio: { bsonType: ["double", "int", "long", "decimal"], minimum: 0 },
          stock_inicial: { bsonType: ["double", "int", "long", "decimal"], minimum: 0, multipleOf: 1 },
          stock_disponible: { bsonType: ["double", "int", "long", "decimal"], minimum: 0, multipleOf: 1 },
          es_vip: { bsonType: "bool" }
        }
      }
    },
    activo: { bsonType: "bool" },
    organizador: { bsonType: "string", minLength: 1 }
  }
};

const esquemaOrdenesCompra = {
  bsonType: "object",
  required: ["_id", "usuario_id", "evento_id", "fecha_compra", "estado", "confirmado", "items", "monto_total", "metodo_pago"],
  properties: {
    _id: { bsonType: "objectId" },
    usuario_id: { bsonType: "objectId", description: "Referencia a usuarios._id." },
    evento_id: { bsonType: "objectId", description: "Referencia a eventos._id." },
    fecha_compra: { bsonType: "date" },
    estado: { bsonType: "string", enum: ["pagada", "pendiente", "cancelada"] },
    confirmado: { bsonType: "bool" },
    items: {
      bsonType: "array",
      minItems: 1,
      items: {
        bsonType: "object",
        required: ["tipo_ticket", "cantidad", "precio_unitario", "subtotal", "es_vip"],
        properties: {
          tipo_ticket: { bsonType: "string", minLength: 1 },
          cantidad: { bsonType: ["double", "int", "long", "decimal"], minimum: 1 },
          precio_unitario: { bsonType: ["double", "int", "long", "decimal"], minimum: 0 },
          subtotal: { bsonType: ["double", "int", "long", "decimal"], minimum: 0 },
          es_vip: { bsonType: "bool" }
        }
      }
    },
    monto_total: { bsonType: ["double", "int", "long", "decimal"], minimum: 0 },
    metodo_pago: { bsonType: "string", enum: ["tarjeta", "transferencia", "Webpay", "debito"] }
  }
};

const esquemaResenas = {
  bsonType: "object",
  required: ["_id", "usuario_id", "evento_id", "puntuacion", "comentario", "fecha_resena", "verificada", "activo"],
  properties: {
    _id: { bsonType: "objectId" },
    usuario_id: { bsonType: "objectId", description: "Referencia a usuarios._id." },
    evento_id: { bsonType: "objectId", description: "Referencia a eventos._id." },
    puntuacion: { bsonType: ["double", "int", "long", "decimal"], minimum: 1, maximum: 5 },
    comentario: { bsonType: "string", minLength: 1 },
    fecha_resena: { bsonType: "date" },
    verificada: { bsonType: "bool" },
    activo: { bsonType: "bool" }
  }
};


db.usuarios.drop();
db.eventos.drop();
db.ordenes_compra.drop();
db.resenas_evaluaciones.drop();

db.createCollection("usuarios", {
  validator: { $jsonSchema: esquemaUsuarios },
  validationLevel: "strict",
  validationAction: "error"
});
db.createCollection("eventos", {
  validator: { $jsonSchema: esquemaEventos },
  validationLevel: "strict",
  validationAction: "error"
});
db.createCollection("ordenes_compra", {
  validator: { $jsonSchema: esquemaOrdenesCompra },
  validationLevel: "strict",
  validationAction: "error"
});
db.createCollection("resenas_evaluaciones", {
  validator: { $jsonSchema: esquemaResenas },
  validationLevel: "strict",
  validationAction: "error"
});

// -----------------------------------------------------------------------------
// 2. Generación de datos de prueba realistas y relacionados
// -----------------------------------------------------------------------------
const ahora = new Date();
const MILISEGUNDOS_DIA = 24 * 60 * 60 * 1000;

const nombres = ["Camila", "Matías", "Valentina", "Benjamín", "Antonia", "Vicente", "Isidora", "Tomás", "Florencia", "Joaquín", "Martina", "Agustín"];
const apellidos = ["Rojas", "Muñoz", "Díaz", "Pérez", "Soto", "Contreras", "Silva", "Martínez", "Sepúlveda", "Morales", "Rodríguez", "López"];
const ciudades = [
  { ciudad: "Santiago", region: "Metropolitana", lat: -33.4489, lon: -70.6693 },
  { ciudad: "Valparaíso", region: "Valparaíso", lat: -33.0472, lon: -71.6127 },
  { ciudad: "Concepción", region: "Biobío", lat: -36.8201, lon: -73.0444 },
  { ciudad: "La Serena", region: "Coquimbo", lat: -29.9027, lon: -71.2520 },
  { ciudad: "Temuco", region: "La Araucanía", lat: -38.7359, lon: -72.5904 }
];
const nombresEventos = [
  "Festival Andes", "Noche de Jazz", "Concierto Aurora", "Teatro del Sur", "Expo Innovación",
  "Festival Costero", "Voces de Chile", "Encuentro Creativo", "Sinfonía Urbana", "Conferencia Digital",
  "Rock en Vivo", "Danza Contemporánea", "Feria de Emprendimiento", "Ciclo de Comedia", "Música al Parque"
];
const categorias = ["concierto", "festival", "teatro", "conferencia"];
const definicionesTickets = [
  { tipo: "General", precioBase: 25000, stockBase: 140, es_vip: false },
  { tipo: "Preferencial", precioBase: 45000, stockBase: 70, es_vip: false },
  { tipo: "VIP", precioBase: 85000, stockBase: 30, es_vip: true }
];


function calcularDigitoVerificador(rutBase) {
  let suma = 0;
  let factor = 2;
  for (let i = rutBase.length - 1; i >= 0; i--) {
    suma += Number(rutBase[i]) * factor;
    factor = factor === 7 ? 2 : factor + 1;
  }
  const resto = 11 - (suma % 11);
  if (resto === 11) return "0";
  if (resto === 10) return "K";
  return String(resto);
}

const usuarios = [];
for (let i = 0; i < 60; i++) {
  const fechaNacimiento = new Date(
    ahora.getFullYear() - 18 - (i % 45),
    (i * 3) % 12,
    1 + ((i * 7) % 27),
    12, 0, 0
  );
  const rutBase = String(17000000 + i);
  usuarios.push({
    _id: new ObjectId(),
    nombre: nombres[i % nombres.length],
    apellido: apellidos[i % apellidos.length],
    rut: rutBase,
    digito_verificador: calcularDigitoVerificador(rutBase),
    correo: `cliente${String(i + 1).padStart(3, "0")}@eventify.test`,
    rol: i % 15 === 0 ? "administrador" : "cliente",
    fecha_nacimiento: fechaNacimiento,
    activo: i % 13 !== 0,
    fecha_registro: new Date(ahora.getTime() - (400 + i * 7) * MILISEGUNDOS_DIA)
  });
}

function normalizarTextoBusqueda(valor) {
  return valor.normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/\s+/g, " ").trim();
}

function claveUbicacion(valor) {
  return valor.normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9]/g, "").toLowerCase();
}

usuarios.forEach(usuario => {
  usuario.nombre_busqueda = normalizarTextoBusqueda(usuario.nombre);
  usuario.apellido_busqueda = normalizarTextoBusqueda(usuario.apellido);
  usuario.nombre_completo_busqueda = normalizarTextoBusqueda(`${usuario.nombre} ${usuario.apellido}`);
  usuario.correo_busqueda = normalizarTextoBusqueda(usuario.correo);
  usuario.rut_busqueda = `${usuario.rut}${usuario.digito_verificador}`.replace(/[^0-9k]/gi, "").toLowerCase();
});

const inicioCalendarioEventos = new Date(ahora.getFullYear(), 3, 1, 20, 0, 0, 0);
// Antes del primer evento usamos un calendario solapado para generar reseñas.
if (inicioCalendarioEventos >= ahora) {
  inicioCalendarioEventos.setMonth(inicioCalendarioEventos.getMonth() - 4);
}
const eventos = [];
for (let i = 0; i < 55; i++) {
  const fechaEvento = new Date(inicioCalendarioEventos.getTime() + i * 7 * MILISEGUNDOS_DIA);
  const fechaFinVenta = new Date(fechaEvento.getTime() - MILISEGUNDOS_DIA);
  const ciudad = ciudades[i % ciudades.length];
  const capacidad = 350 + (i % 10) * 40;

  const ticketsDisponibles = definicionesTickets.map((definicion, indiceTicket) => ({
    tipo: definicion.tipo,
    precio: definicion.precioBase + (i % 5) * (indiceTicket === 1 ? 1500 : 1200),
    stock_inicial: definicion.stockBase + (i % 4) * 10,
    stock_disponible: definicion.stockBase + (i % 4) * 10,
    es_vip: definicion.es_vip
  }));

  eventos.push({
    _id: new ObjectId(),
    nombre: `${nombresEventos[i % nombresEventos.length]} - Edición ${i + 1}`,
    descripcion: `Evento de ${categorias[i % categorias.length]} organizado por Eventify Global en ${ciudad.ciudad}.`,
    categoria: categorias[i % categorias.length],
    fecha_evento: fechaEvento,
    fecha_fin_venta: fechaFinVenta,
    ubicacion: {
      calle: ["Av. Principal 123", "Calle del Puerto 450", "Av. del Parque 890", "Los Aromos 220", "Camino Central 770"][i % 5],
      ciudad: ciudad.ciudad,
      ciudad_key: claveUbicacion(ciudad.ciudad),
      region: ciudad.region,
      region_key: claveUbicacion(ciudad.region),
      coordenadas: { lat: ciudad.lat, lon: ciudad.lon },
      capacidad: NumberInt(capacidad)
    },
    tickets_disponibles: ticketsDisponibles,
    activo: fechaEvento > ahora,
    organizador: `Productora Eventify ${(i % 8) + 1}`
  });
}

const ordenesCompra = [];
for (let i = 0; i < 660; i++) {
  const evento = eventos[i % eventos.length];
  const usuario = usuarios[(i * 7) % usuarios.length];
  const estado = i % 10 < 7 ? "pagada" : (i % 10 < 9 ? "pendiente" : "cancelada");
  const cantidadItems = i % 4 === 0 ? 2 : 1;
  const items = [];
  let montoTotal = 0;

  for (let j = 0; j < cantidadItems; j++) {
    const ticket = evento.tickets_disponibles[(i + j) % evento.tickets_disponibles.length];
    const cantidad = 1 + ((i + j) % 3);
    const subtotal = ticket.precio * cantidad;
    items.push({
      tipo_ticket: ticket.tipo,
      cantidad: cantidad,
      precio_unitario: ticket.precio,
      subtotal: subtotal,
      es_vip: ticket.es_vip
    });
    montoTotal += subtotal;
  }

  const diasAntesDelEvento = 10 + ((i * 7) % 120);
  ordenesCompra.push({
    _id: new ObjectId(),
    usuario_id: usuario._id,
    evento_id: evento._id,
    fecha_compra: new Date(evento.fecha_evento.getTime() - diasAntesDelEvento * MILISEGUNDOS_DIA),
    estado: estado,
    confirmado: estado === "pagada",
    items: items,
    monto_total: montoTotal,
    metodo_pago: ["tarjeta", "transferencia", "Webpay", "debito"][i % 4]
  });
}


const eventosPorId = new Map(eventos.map(evento => [evento._id.toString(), evento]));
for (const orden of ordenesCompra) {
  if (orden.estado !== "pagada" || orden.confirmado !== true) continue;

  const evento = eventosPorId.get(orden.evento_id.toString());
  for (const item of orden.items) {
    const ticket = evento.tickets_disponibles.find(t => t.tipo === item.tipo_ticket);
    if (!ticket) {
      throw new Error(`No existe el tipo de ticket ${item.tipo_ticket} en el evento ${evento.nombre}.`);
    }
    if (ticket.stock_disponible < item.cantidad) {
      throw new Error(`Stock insuficiente en datos de prueba: ${evento.nombre}, ticket ${ticket.tipo}.`);
    }
    ticket.stock_disponible -= item.cantidad;
  }
}

const eventosPasados = eventos.filter(evento => evento.fecha_evento < ahora);
const comentarios = [
  "Muy buena organización y excelente experiencia.",
  "El evento estuvo entretenido, aunque hubo filas al ingresar.",
  "Buena acústica y personal amable.",
  "La ubicación fue cómoda y el espectáculo cumplió las expectativas.",
  "Me gustó el evento; sería útil mejorar la señalización.",
  "Una experiencia recomendable para volver.",
  "El acceso fue lento, pero el evento estuvo muy bien.",
  "Excelente producción y buena vista desde el sector asignado."
];
const resenasEvaluaciones = [];
for (let i = 0; i < 65; i++) {
  const evento = eventosPasados[i % eventosPasados.length];
  const diasDesdeEvento = Math.max(1, Math.floor((ahora.getTime() - evento.fecha_evento.getTime()) / MILISEGUNDOS_DIA));
  const rangoDias = Math.max(1, Math.min(30, diasDesdeEvento));
  const fechaResena = new Date(evento.fecha_evento.getTime() + (1 + (i % rangoDias)) * MILISEGUNDOS_DIA);
  resenasEvaluaciones.push({
    _id: new ObjectId(),
    usuario_id: usuarios[(i * 11 + 3) % usuarios.length]._id,
    evento_id: evento._id,
    puntuacion: 1 + (i % 5),
    comentario: comentarios[i % comentarios.length],
    fecha_resena: fechaResena,
    verificada: i % 4 !== 0,
    activo: true
  });
}



db.usuarios.insertMany(usuarios);
db.eventos.insertMany(eventos);
db.ordenes_compra.insertMany(ordenesCompra);
db.resenas_evaluaciones.insertMany(resenasEvaluaciones);


db.usuarios.createIndex({ correo: 1 }, { unique: true, name: "uq_usuarios_correo" });
db.usuarios.createIndex({ rut_busqueda: 1 }, { unique: true, name: "uq_usuarios_rut" });
db.usuarios.createIndex({ nombre_busqueda: 1 }, { name: "ix_usuarios_nombre_busqueda" });
db.usuarios.createIndex({ apellido_busqueda: 1 }, { name: "ix_usuarios_apellido_busqueda" });
db.usuarios.createIndex({ nombre_completo_busqueda: 1 }, { name: "ix_usuarios_nombre_completo_busqueda" });
db.usuarios.createIndex({ correo_busqueda: 1 }, { name: "ix_usuarios_correo_busqueda" });
db.eventos.createIndex({ "ubicacion.ciudad": 1, fecha_evento: 1 }, { name: "ix_eventos_ciudad_fecha" });

// Tickets económicos: la API filtra por ciudad normalizada exacta y luego
// por un rango de fecha_evento. Ese orden acota el recorrido a una ciudad
// y permite recorrer sus fechas de menor a mayor.
db.eventos.createIndex({ "ubicacion.ciudad_key": 1, fecha_evento: 1 }, { name: "ix_eventos_ciudad_key_fecha" });

// Compras por usuario: usuario_id acota el $match inicial a un comprador.
// fecha_compra ordena las claves dentro del comprador. La API ordena el
// detalle final después de desglosar los ítems de las órdenes.
db.ordenes_compra.createIndex({ usuario_id: 1, fecha_compra: -1 }, { name: "ix_ordenes_usuario_fecha" });

// Ventas, ocupación y alertas: el $lookup busca las órdenes de cada evento
// por evento_id y restringe el rango a estado "pagada". El pipeline comprueba
// confirmado por separado antes de sumar los ítems de las órdenes.
db.ordenes_compra.createIndex({ evento_id: 1, estado: 1 }, { name: "ix_ordenes_evento_estado" });
db.resenas_evaluaciones.createIndex({ evento_id: 1, fecha_resena: -1 }, { name: "ix_resenas_evento_fecha" });




// =============================================================================
// >>> INICIO CONSULTA 1 PARTE 1 - DETALLE DE COMPRAS POR USUARIO Y CIUDAD

db = db.getSiblingDB('eventify_db');
db.ordenes_compra.aggregate([
  {
    $match: {
      usuario_id: db.usuarios.findOne({ correo: "cliente001@eventify.test" })._id,
      estado: "pagada",
      confirmado: true
    }
  },
  {
    $lookup: {
      from: "eventos",
      localField: "evento_id",
      foreignField: "_id",
      as: "evento"
    }
  },
  { $unwind: "$evento" },
  { $match: { "evento.ubicacion.ciudad": "Santiago" } },
  { $unwind: "$items" },
  {
    $project: {
      _id: 0,
      orden_id: "$_id",
      fecha_compra: 1,
      nombre_evento: "$evento.nombre",
      ciudad: "$evento.ubicacion.ciudad",
      tipo_ticket: "$items.tipo_ticket",
      cantidad: "$items.cantidad",
      precio_unitario: "$items.precio_unitario",
      subtotal: "$items.subtotal"
    }
  },
  { $sort: { fecha_compra: -1 } }
])
// <<< FIN CONSULTA 1A <<<


// =============================================================================
// >>> INICIO CONSULTA 1 PARTE 2 - RESUMEN DE GASTO POR USUARIO Y CIUDAD

db = db.getSiblingDB('eventify_db');
db.ordenes_compra.aggregate([
  {
    $match: {
      usuario_id: db.usuarios.findOne({ correo: "cliente001@eventify.test" })._id,
      estado: "pagada",
      confirmado: true
    }
  },
  {
    $lookup: {
      from: "eventos",
      localField: "evento_id",
      foreignField: "_id",
      as: "evento"
    }
  },
  { $unwind: "$evento" },
  { $match: { "evento.ubicacion.ciudad": "Santiago" } },
  { $unwind: "$items" },
  {
    $group: {
      _id: null,
      gasto_total: { $sum: "$items.subtotal" },
      tickets_comprados: { $sum: "$items.cantidad" },
      ordenes: { $addToSet: "$_id" }
    }
  },
  {
    $project: {
      _id: 0,
      gasto_total: 1,
      tickets_comprados: 1,
      cantidad_ordenes: { $size: "$ordenes" }
    }
  }
])
// <<< FIN CONSULTA 1B <<<


// =============================================================================
// >>> INICIO CONSULTA 2 - REPORTE DE VENTAS POR EVENTO
db = db.getSiblingDB('eventify_db');
db.eventos.aggregate([
  {
    $lookup: {
      from: "ordenes_compra",
      let: { idEvento: "$_id" },
      pipeline: [
        {
          $match: {
            $expr: {
              $and: [
                { $eq: ["$evento_id", "$$idEvento"] },
                { $eq: ["$estado", "pagada"] },
                { $eq: ["$confirmado", true] }
              ]
            }
          }
        },
        { $unwind: "$items" },
        {
          $group: {
            _id: null,
            total_recaudado: { $sum: "$items.subtotal" },
            tickets_vendidos: { $sum: "$items.cantidad" }
          }
        },
        { $project: { _id: 0, total_recaudado: 1, tickets_vendidos: 1 } }
      ],
      as: "ventas"
    }
  },
  {
    $set: {
      resumen_ventas: {
        $ifNull: [
          { $arrayElemAt: ["$ventas", 0] },
          { total_recaudado: 0, tickets_vendidos: 0 }
        ]
      },
      stock_inicial_total: { $sum: "$tickets_disponibles.stock_inicial" }
    }
  },
  {
    $set: {
      porcentaje_venta: {
        $cond: [
          { $gt: ["$stock_inicial_total", 0] },
          { $multiply: [{ $divide: ["$resumen_ventas.tickets_vendidos", "$stock_inicial_total"] }, 100] },
          0
        ]
      }
    }
  },
  {
    $set: {
      rendimiento: {
        $cond: [
          { $gte: ["$porcentaje_venta", 10] },
          "Exitoso",
          "Por Mejorar"
        ]
      }
    }
  },
  {
    $project: {
      _id: 0,
      evento_id: "$_id",
      nombre: 1,
      categoria: 1,
      fecha_evento: 1,
      ciudad: "$ubicacion.ciudad",
      total_recaudado: "$resumen_ventas.total_recaudado",
      tickets_vendidos: "$resumen_ventas.tickets_vendidos",
      stock_inicial_total: 1,
      porcentaje_venta: { $round: ["$porcentaje_venta", 2] },
      rendimiento: 1
    }
  },
  { $sort: { porcentaje_venta: -1, nombre: 1 } }
])
// <<< FIN CONSULTA 2 <<<


// =============================================================================
// >>> INICIO CONSULTA 3 - EVENTOS FUTUROS CON TICKETS BAJO UN PRECIO 
db = db.getSiblingDB('eventify_db');
db.eventos.aggregate([
  {
    $match: {
      $expr: { $and: [{ $gt: ["$fecha_evento", "$$NOW"] }, { $gt: ["$fecha_fin_venta", "$$NOW"] }] },
      "ubicacion.ciudad": "Santiago",
      activo: true
    }
  },
  {
    $set: {
      tickets_filtrados: {
        $filter: {
          input: "$tickets_disponibles",
          as: "ticket",
          cond: {
            $and: [
              { $gt: ["$$ticket.stock_disponible", 0] },
              { $lt: ["$$ticket.precio", 50000] }
            ]
          }
        }
      }
    }
  },
  { $match: { $expr: { $gt: [{ $size: "$tickets_filtrados" }, 0] } } },
  {
    $project: {
      _id: 0,
      nombre: 1,
      categoria: 1,
      fecha_evento: 1,
      ciudad: "$ubicacion.ciudad",
      tickets_disponibles: "$tickets_filtrados"
    }
  },
  { $sort: { fecha_evento: 1 } }
])
// <<< FIN CONSULTA 3 <<<


// =============================================================================
// >>> INICIO CONSULTA 4 - ALERTAS DE EVENTOS PRÓXIMOS CON BAJA VENTA 
db = db.getSiblingDB('eventify_db');
db.eventos.aggregate([
  { $match: { fecha_evento: { $gte: new Date() }, activo: true } },
  {
    $lookup: {
      from: "ordenes_compra",
      let: { idEvento: "$_id" },
      pipeline: [
        {
          $match: {
            $expr: {
              $and: [
                { $eq: ["$evento_id", "$$idEvento"] },
                { $eq: ["$estado", "pagada"] },
                { $eq: ["$confirmado", true] }
              ]
            }
          }
        },
        { $unwind: "$items" },
        {
          $group: {
            _id: null,
            tickets_vendidos: { $sum: "$items.cantidad" },
            ingresos: { $sum: "$items.subtotal" },
            ultima_venta: { $max: "$fecha_compra" }
          }
        },
        { $project: { _id: 0, tickets_vendidos: 1, ingresos: 1, ultima_venta: 1 } }
      ],
      as: "ventas_agregadas"
    }
  },
  {
    $set: {
      resumen_ventas: {
        $ifNull: [
          { $arrayElemAt: ["$ventas_agregadas", 0] },
          { tickets_vendidos: 0, ingresos: 0, ultima_venta: null }
        ]
      },
      dias_para_evento: {
        $dateDiff: { startDate: new Date(), endDate: "$fecha_evento", unit: "day" }
      },
      stock_inicial_total: { $sum: "$tickets_disponibles.stock_inicial" },
      stock_disponible_total: { $sum: "$tickets_disponibles.stock_disponible" },
      tickets_promocionables: {
        $filter: {
          input: "$tickets_disponibles",
          as: "ticket",
          cond: {
            $and: [
              { $gt: ["$$ticket.stock_disponible", 0] },
              { $lte: ["$$ticket.precio", 50000] }
            ]
          }
        }
      }
    }
  },
  {
    $set: {
      porcentaje_vendido: {
        $cond: [
          { $gt: ["$stock_inicial_total", 0] },
          { $multiply: [{ $divide: ["$resumen_ventas.tickets_vendidos", "$stock_inicial_total"] }, 100] },
          0
        ]
      }
    }
  },
  {
    $set: {
      nivel_riesgo: {
        $switch: {
          branches: [
            {
              case: { $and: [{ $lte: ["$dias_para_evento", 7] }, { $lt: ["$porcentaje_vendido", 10] }] },
              then: "Crítico"
            },
            {
              case: { $and: [{ $lte: ["$dias_para_evento", 30] }, { $lt: ["$porcentaje_vendido", 20] }] },
              then: "Alto"
            },
            {
              case: { $lt: ["$porcentaje_vendido", 30] },
              then: "Medio"
            }
          ],
          default: "Bajo"
        }
      }
    }
  },
  { $match: { nivel_riesgo: { $in: ["Crítico", "Alto"] } } },
  {
    $project: {
      _id: 0,
      nombre: 1,
      categoria: 1,
      ciudad: "$ubicacion.ciudad",
      fecha_evento: 1,
      dias_para_evento: 1,
      tickets_vendidos: "$resumen_ventas.tickets_vendidos",
      ingresos: "$resumen_ventas.ingresos",
      stock_inicial_total: 1,
      stock_disponible_total: 1,
      porcentaje_vendido: { $round: ["$porcentaje_vendido", 2] },
      nivel_riesgo: 1,
      tickets_promocionables: 1
    }
  },
  { $sort: { dias_para_evento: 1, porcentaje_vendido: 1 } }
])

