# Eventify Analytics

**BDY0101 - Examen Transversal**

Eventify Analytics reúne la administración de eventos y usuarios con el análisis de ventas de entradas. El proyecto usa MongoDB para almacenar y agregar los datos, FastAPI para exponerlos mediante HTTP y Streamlit con Plotly para visualizarlos. Los datos de la entrega son simulados.

## 1. Arquitectura

```text
Streamlit + Plotly ── HTTP/JSON ──> FastAPI ── PyMongo ──> MongoDB
                                     │
                                Controller → Service
                                     │
                                  Model
```

| Módulo | Responsabilidad |
| --- | --- |
| [`frontend/app.py`](frontend/app.py) | Formularios, gráficos y consumo de la API con `requests`. |
| [`backend/main.py`](backend/main.py) | Configuración de FastAPI, registro de rutas y manejo de errores HTTP. |
| [`backend/controllers/`](backend/controllers/) | Rutas HTTP, validación de parámetros y traducción de las respuestas a JSON. |
| [`backend/models/`](backend/models/) | Contratos Pydantic y tipos compartidos para validar entradas y estructurar respuestas. |
| [`backend/services/`](backend/services/) | Operaciones CRUD, reglas de negocio y pipelines de agregación. |
| [`backend/config/database.py`](backend/config/database.py) | Configuración de la conexión y cliente PyMongo compartido por los servicios. |
| [`Eventify_db.mongodb.js`](Eventify_db.mongodb.js) | Validadores, datos de ejemplo, índices y consultas de referencia. |

Por ejemplo, `GET /health` entra por [el controlador de sistema](backend/controllers/sistema.py), que llama a [su servicio](backend/services/sistema.py). El servicio ejecuta el `ping` mediante el cliente configurado en `config/database.py`. Las rutas de negocio siguen el mismo reparto de responsabilidades.

## 2. Instalación y ejecución

Requisitos locales para Windows: Python 3.10 o superior, MongoDB Community 5.0 o superior y `mongosh`. Ejecuta los comandos desde la raíz del proyecto.

**1. Prepara el entorno.**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env.example` apunta a MongoDB en `localhost:27017` y a FastAPI en `localhost:8000`. El backend usa `MONGO_URI` y `MONGO_DB`. Streamlit usa `API_URL`, que incluye el prefijo `/api/v1`.

**2. Carga los datos de ejemplo con MongoDB iniciado.**

El script apunta a `eventify_db` y elimina y recrea sus cuatro colecciones. Ejecútalo solo sobre una base local de prueba cuyos datos puedas reemplazar.

```powershell
mongosh "mongodb://localhost:27017/eventify_db" --file Eventify_db.mongodb.js
```

**3. Inicia la API y el dashboard en terminales separadas.**

```powershell
python -m uvicorn backend.main:app --reload
```

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run frontend/app.py
```

Abre [Swagger](http://localhost:8000/docs) para consultar el contrato de la API, [`/health`](http://localhost:8000/health) para verificar MongoDB y [el dashboard](http://localhost:8501) para usar el panel.

## 3. Modelo de datos

| Colección | Documentos de la carga inicial | Diseño |
| --- | --- |
| `usuarios` | Datos de cuenta y campos normalizados de búsqueda. MongoDB aplica unicidad al correo y al RUT normalizado. |
| `eventos` | Ubicación y tipos de ticket embebidos, con precio y stock por tipo. |
| `ordenes_compra` | Referencias `ObjectId` a usuario y evento. Cada ítem conserva cantidad, precio unitario y subtotal de la compra. |
| `resenas_evaluaciones` | Referencias `ObjectId` a usuario y evento, puntuación y comentario. |

Las cuatro colecciones usan `$jsonSchema` con nivel `strict` y acción `error`. Pydantic valida el contrato de entrada. Los servicios comprueban reglas como el dígito verificador del RUT, el cierre de venta y la consistencia entre stock inicial y disponible. MongoDB comprueba el esquema BSON al escribir.

## 4. API y dashboard

Las rutas de negocio usan el prefijo `/api/v1`. Los listados admiten `skip` y `limit`, con 50 registros por defecto y un máximo de 200. Swagger muestra los filtros y cuerpos de cada endpoint.

| Módulo | Operaciones |
| --- | --- |
| `/usuarios` | Listado, conteo, consulta por ID, creación y actualización parcial. El campo `activo` permite desactivar y reactivar. |
| `/eventos` | Listado, conteo, catálogo de ubicaciones, consulta por ID, creación, actualización parcial y baja lógica mediante `DELETE`. |
| `/consultas` | Detalle de compras, gasto por ciudad, ventas por evento, tickets económicos y alertas de baja venta. |
| `/kpis` | Ventas globales y ocupación, ticket promedio y satisfacción. |

En los `PUT` se conservan los campos omitidos. Si se modifica `ubicacion` o `tickets_disponibles`, se envía el objeto o arreglo completo. La baja lógica conserva el documento y el historial de ventas. La API usa `200` para lecturas y actualizaciones, `201` para creaciones, `404` para recursos inexistentes, `409` para conflictos, `422` para validaciones y `503` para fallos de conexión a MongoDB.

El dashboard limpia su caché al guardar desde la administración. Para cambios hechos en Swagger o en MongoDB, pulsa **Actualizar datos** para volver a consultar la API. Las lecturas cacheadas vencen a los 60 segundos.

### Consultas e indicadores

- **Gasto por ciudad.** Cruza órdenes y eventos con `$lookup`, desglosa ítems con `$unwind` y cuenta órdenes únicas. El detalle por usuario y ciudad usa `$facet` para obtener el resumen y la página de resultados con el mismo filtro.
- **Ventas por evento.** Calcula ingresos y tickets vendidos a partir de órdenes pagadas y confirmadas. La ocupación divide los tickets vendidos por el stock inicial.
- **Tickets económicos.** Busca eventos activos y futuros con venta abierta. `$filter` conserva los tipos de ticket con stock disponible y precio inferior al límite.
- **Alertas de baja venta.** Clasifica como crítico un evento a siete días o menos con menos del 10 % vendido. Clasifica como alto un evento a 30 días o menos con menos del 20 % vendido que no haya quedado en el nivel crítico. Para ventas abiertas, identifica tickets promocionables con stock y precio de hasta $50.000.

Los KPIs globales incluyen la recaudación de órdenes pagadas y confirmadas, la ocupación sobre el stock inicial de todos los eventos registrados, el promedio de `monto_total` por orden válida y el promedio de puntuación de reseñas activas. Editar el precio del catálogo afecta las búsquedas de tickets. Los ingresos históricos se calculan con el subtotal guardado en cada orden.

### Hallazgos de los datos simulados

- Valparaíso y Santiago registraron 132 órdenes y 330 tickets cada uno. Valparaíso recaudó $20.779.000 y Santiago $20.350.000. La diferencia de $429.000 justifica revisar el precio y la mezcla de tipos de entrada antes de decidir una promoción.
- Festival Costero, edición 36, figuró como alerta crítica con 9,09 % vendido al momento de la revisión. El panel permite revisar los tipos de entrada que califican para una promoción y seguir la ocupación después de una campaña.

## 5. Índices y evidencia de rendimiento

El [script de MongoDB](Eventify_db.mongodb.js#L375) justifica los tres índices seleccionados. La comparación ejecutada sobre los pipelines de la API conservó los mismos resultados con y sin índice. Las dos primeras filas cuentan los documentos que examinó el cursor inicial. La tercera mide la colección de órdenes dentro del `$lookup`.

| Consulta | Índice | Sin índice | Con índice |
| --- | --- | ---: | ---: |
| Eventos futuros en Santiago | `ix_eventos_ciudad_key_fecha` | 56 | 4 |
| Órdenes confirmadas de un usuario | `ix_ordenes_usuario_fecha` | 660 | 11 |
| Órdenes pagadas por evento | `ix_ordenes_evento_estado` | 36.960 | 462 |

En el tercer caso, los escaneos completos de órdenes bajaron de **56 a 0**. Con el índice, MongoDB todavía examinó 462 documentos para comprobar las coincidencias. `totalDocsExamined` mide lecturas de documentos y puede contar el mismo documento varias veces.

### Reproducción en MongoDB Shell

Abre `mongosh` desde PowerShell con `mongosh "mongodb://localhost:27017/eventify_db"`. Cuando aparezca `eventify_db>`, pega un bloque completo a la vez. Estas pruebas manuales aíslan las etapas que aprovechan los índices y muestran los documentos examinados y devueltos. Las cifras de referencia corresponden a una copia con 56 eventos y 660 órdenes. Una carga inicial, una fecha distinta o la selección de otro comprador pueden producir cifras diferentes.

**Eventos futuros en Santiago**

```javascript
{
  const fecha = ISODate("2026-11-30T03:19:05Z");
  const pipeline = [
    { $match: { "ubicacion.ciudad_key": "santiago", fecha_evento: { $gt: fecha }, fecha_fin_venta: { $gt: fecha }, activo: true } },
    { $sort: { fecha_evento: 1 } }
  ];
  for (const hint of [{ $natural: 1 }, null]) {
    const consulta = { aggregate: "eventos", pipeline, cursor: {}, ...(hint ? { hint } : {}) };
    const { executionStats: s } = db.runCommand({ explain: consulta, verbosity: "executionStats" });
    printjson({ plan: hint ? "Escaneo completo" : "Plan elegido", examinados: s.totalDocsExamined, devueltos: s.nReturned });
  }
}
```

**Órdenes confirmadas de un usuario**

```javascript
{
  const confirmada = { estado: "pagada", confirmado: true };
  const usuario_id = db.ordenes_compra.findOne(confirmada).usuario_id;
  const pipeline = [{ $match: { ...confirmada, usuario_id } }];
  for (const hint of [{ $natural: 1 }, null]) {
    const consulta = { aggregate: "ordenes_compra", pipeline, cursor: {}, ...(hint ? { hint } : {}) };
    const { executionStats: s } = db.runCommand({ explain: consulta, verbosity: "executionStats" });
    printjson({ plan: hint ? "Escaneo completo" : "Plan elegido", examinados: s.totalDocsExamined, devueltos: s.nReturned });
  }
}
```

**Órdenes pagadas por evento**

Este bloque mide el `$lookup` en una base temporal, primero sin el índice y luego con él. Al finalizar elimina la copia.

```javascript
{
  const copia = db.getSiblingDB("eventify_explain_" + new ObjectId().toHexString());
  const pipeline = [{ $lookup: { from: "ordenes_compra", let: { evento: "$_id" }, pipeline: [
    { $match: { estado: "pagada", confirmado: true, $expr: { $eq: ["$evento_id", "$$evento"] } } },
    { $unwind: "$items" },
    { $group: { _id: null, total_recaudado: { $sum: "$items.subtotal" }, tickets_vendidos: { $sum: "$items.cantidad" } } }
  ], as: "ventas" } }];
  try {
    copia.eventos.insertMany(db.eventos.find().toArray());
    copia.ordenes_compra.insertMany(db.ordenes_compra.find().toArray());
    for (const conIndice of [false, true]) {
      if (conIndice) copia.ordenes_compra.createIndex({ evento_id: 1, estado: 1 }, { name: "ix_ordenes_evento_estado" });
      const consulta = { aggregate: "eventos", pipeline, cursor: {} };
      const plan = copia.runCommand({ explain: consulta, verbosity: "executionStats" });
      const s = plan.stages.find(etapa => etapa.$lookup);
      printjson({ indices: s.indexesUsed, examinados: Number(s.totalDocsExamined), escaneos: Number(s.collectionScans), devueltos: Number(s.nReturned) });
    }
  } finally {
    copia.dropDatabase();
  }
}
```

## 6. Verificación funcional

1. Consulta `GET /health` y `GET /api/v1/kpis`. El primero debe responder `200` con MongoDB conectado y el segundo debe devolver los tres grupos de indicadores.
2. En Swagger, prueba `GET /api/v1/eventos/abc`. Debe devolver `422` porque el ID tiene un formato inválido. Un `ObjectId` válido que no exista debe devolver `404`.
3. En una base de prueba, elige un evento con ventas confirmadas y anota la ocupación por evento y la global. En Streamlit, ajusta el stock inicial de un tipo de ticket a un entero válido, mayor o igual que su stock disponible. Guarda y verifica el valor con `GET /api/v1/eventos/{id}`. Vuelve al gráfico y al KPI para comprobar cómo cambia la ocupación. Al terminar, restaura el valor de prueba.

## 7. Uso de inteligencia artificial

Nos enfocamos en comprender el funcionamiento del sistema y el problema de Eventify para usar la inteligencia artificial con criterio como apoyo en la escritura de código. Revisamos el código con el modelo de datos y las reglas de negocio a la vista. Para comprobar su comportamiento, contrastamos respuestas de la API, resultados de agregación y planes de ejecución con los datos de prueba.
