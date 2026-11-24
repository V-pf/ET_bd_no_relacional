# Eventify Analytics

Evaluación 3 · BDY0101 · Eventify Global

Aplicación local para consultar ventas, encontrar tickets disponibles y administrar eventos y usuarios. Streamlit lee y modifica datos mediante la API REST de FastAPI. PyMongo ejecuta las operaciones y agregaciones en MongoDB.

## Arquitectura

```mermaid
flowchart TB
    U["Persona usuaria · navegador"] --> F["Streamlit · Plotly · puerto 8501"]
    F -->|"HTTP JSON con requests"| C["FastAPI · controllers · puerto 8000"]
    C -->|"Valida entrada y serializa salida"| M["Modelos Pydantic"]
    C -->|"Invoca operaciones y consultas"| S["Servicios · reglas, CRUD y agregaciones"]
    S -->|"Usa tipos compartidos"| M
    S --> D["database.py · cliente PyMongo"]
    D -->|"BSON"| B["MongoDB local · eventify_db · puerto 27017"]
    B --- T["usuarios · eventos · ordenes_compra · resenas_evaluaciones"]
```

## Instalación y ejecución

Eventify usa MongoDB Atlas para guardar los datos. FastAPI y Streamlit se ejecutan en tu equipo.

### 1. Instala las dependencias

Instala Python 3.13. Descarga o clona el proyecto y abre una terminal en `eventify_analytics`, donde está `requirements.txt`.

**Windows (PowerShell)**

```powershell
py -3.13 -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath '.env')) { Copy-Item -LiteralPath '.env.example' -Destination '.env' }
```

### 2. Configura la conexión a Atlas

En tu clúster de Atlas, abre **Connect → Drivers → Python** y copia la URI. Reemplaza `<db_password>` por la contraseña del usuario de base de datos y verifica que la IP pública de tu equipo esté permitida en Atlas. Si la contraseña contiene caracteres reservados de la URI, codifícalos. [Conexión a Atlas desde Python](https://www.mongodb.com/docs/atlas/driver-connection/)

Abre `.env` en la raíz del proyecto y reemplaza el valor completo de `MONGO_URI` por tu URI de Atlas. Guarda las credenciales en `.env` y comparte `.env.example` como plantilla.

```.env
MONGO_URI=mongodb+srv://USUARIO:CONTRASENA@CLUSTER.mongodb.net/
MONGO_DB=eventify_db
API_URL=http://127.0.0.1:8000/api/v1
```

### 3. Carga los datos de prueba si hace falta

Si `eventify_db` ya está cargada en el clúster, pasa al paso 4. **El script de carga borra y recrea las cuatro colecciones de `eventify_db`. Ejecútalo solo para poblar una base vacía o restablecer los datos de prueba.**

Para cargarla, conecta la extensión **MongoDB para VS Code** al clúster de Atlas. Abre `Eventify_db.mongodb.js`, comprueba que el clúster correcto sea la conexión activa y pulsa **▶ Run All From Playground**. El script crea los validadores e índices e inserta 60 usuarios, 55 eventos, 660 órdenes y 65 reseñas. [MongoDB Playgrounds en VS Code](https://www.mongodb.com/docs/mongodb-vscode/playgrounds/)

### 4. Inicia la API y el panel

Abre dos terminales en la raíz del proyecto y déjalas abiertas mientras usas Eventify.

**Terminal 1 · API de FastAPI**

```powershell
.\.venv-local\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Abre [la verificación de conexión](http://127.0.0.1:8000/health). Si devuelve `{"estado":"ok","mongodb":"conectado"}`, la API llegó a Atlas. Puedes probar las rutas en [Swagger](http://127.0.0.1:8000/docs).

**Terminal 2 · Panel de Streamlit**

```powershell
.\.venv-local\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

Abre [Eventify Analytics](http://127.0.0.1:8501). El botón **Actualizar datos** vuelve a consultar la API. Las ediciones guardadas desde Administración actualizan el panel.

Para volver a abrir el proyecto en el mismo equipo, repite el paso 4. Detén cada proceso con `Ctrl+C` en su terminal.

## Endpoints

Todos los recursos de negocio se sirven bajo `/api/v1`. Los listados devuelven un arreglo y usan `skip=0`, `limit=50` por defecto. El máximo de `limit` es 200.

| Método | Ruta | Descripción | Parámetros o cuerpo |
| --- | --- | --- | --- |
| GET | `/health` | Hace ping a MongoDB | — |
| GET | `/docs` | Abre Swagger UI | — |
| GET | `/redoc` | Abre ReDoc | — |
| GET | `/openapi.json` | Describe el contrato OpenAPI | — |
| GET | `/api/v1/usuarios` | Lista usuarios | `skip`, `limit`, `activo`, `rol`, `buscar`, `campo_busqueda` (`nombre`, `correo` o `rut`) |
| GET | `/api/v1/usuarios/conteo` | Cuenta usuarios con los mismos filtros del listado | `activo`, `rol`, `buscar`, `campo_busqueda` |
| GET | `/api/v1/usuarios/{id}` | Devuelve un usuario | `id` |
| POST | `/api/v1/usuarios` | Crea un usuario | `UsuarioCrear` |
| PUT | `/api/v1/usuarios/{id}` | Actualiza los campos enviados | `id`, `UsuarioActualizar` |
| GET | `/api/v1/eventos` | Lista eventos; la ciudad ignora tildes, espacios, signos y mayúsculas | `skip`, `limit`, `activo`, `ciudad`, `categoria`, `nombre` (coincidencia parcial, sin distinguir mayúsculas) |
| GET | `/api/v1/eventos/conteo` | Cuenta eventos con los mismos filtros normalizados del listado | `activo`, `ciudad`, `categoria`, `nombre` |
| GET | `/api/v1/eventos/catalogo-ubicaciones` | Devuelve pares existentes de ciudad y región con claves normalizadas | — |
| GET | `/api/v1/eventos/{id}` | Devuelve un evento | `id` |
| POST | `/api/v1/eventos` | Crea un evento | `EventoCrear` |
| PUT | `/api/v1/eventos/{id}` | Actualiza los campos enviados | `id`, `EventoActualizar` |
| DELETE | `/api/v1/eventos/{id}` | Marca el evento como inactivo | `id` |
| GET | `/api/v1/consultas/compras-usuario` | Desglosa los ítems y resume el gasto de un usuario usando la misma clave normalizada de ciudad | `correo`, `ciudad`, `skip`, `limit` |
| GET | `/api/v1/consultas/usuarios/{usuario_id}/ciudades-con-compras` | Lista ciudades con compras pagadas y confirmadas del usuario | `usuario_id` |
| GET | `/api/v1/consultas/usuarios/{usuario_id}/compras-por-ciudad` | Resume y pagina las líneas de compra del usuario en una ciudad | `usuario_id`, `ciudad`, `skip`, `limit` |
| GET | `/api/v1/consultas/gasto-por-ciudad` | Agrupa gasto, tickets y órdenes por ciudad | — |
| GET | `/api/v1/consultas/ventas-por-evento` | Calcula recaudación y ocupación de cada evento | `umbral` de 0 a 100, por defecto 10 |
| GET | `/api/v1/consultas/eventos-tickets-baratos` | Lista eventos futuros activos con tickets en stock bajo el límite; normaliza la ciudad como el listado | `ciudad`, `precio_max` por defecto 50000 |
| GET | `/api/v1/consultas/ciudades` | Devuelve las ciudades distintas del catálogo | — |
| GET | `/api/v1/consultas/alertas-baja-venta` | Lista alertas en nivel Crítico o Alto | — |
| GET | `/api/v1/kpis` | Consolida los tres indicadores | — |

La API de usuarios permite crear, leer y actualizar. Para desactivar o reactivar un usuario, usa `PUT /api/v1/usuarios/{id}` con `{"activo":false}` o `{"activo":true}`. En la interfaz, cambia la casilla **Activo** y pulsa **Guardar estados**. Los eventos sí permiten baja lógica mediante `DELETE /api/v1/eventos/{id}`. Las operaciones de creación responden `201`; las lecturas, actualizaciones y bajas de eventos responden `200`. Un registro inexistente devuelve `404`. Un correo duplicado o una escritura concurrente durante un PUT devuelve `409`. Un ID mal formado, un cuerpo inválido o un documento rechazado por el validador BSON devuelve `422`. La API devuelve `503` si pierde la conexión con MongoDB. Swagger documenta los cuerpos de entrada y salida de las rutas disponibles.

## Indicadores de negocio

| Indicador | Cálculo en MongoDB | Para qué sirve |
| --- | --- | --- |
| Ventas globales y ocupación | Suma de subtotales de órdenes pagadas y confirmadas de todos los eventos registrados. Para la ocupación, tickets vendidos ÷ stock inicial de todos los eventos registrados × 100. | Mide ingresos históricos y qué parte de la oferta total registrada ya se vendió. |
| Ticket promedio | Promedio de `monto_total` por orden pagada y confirmada. | Estima el valor de una compra típica aunque una orden incluya varios tipos de ticket. |
| Satisfacción | Promedio de `puntuacion` de reseñas activas asociadas a cualquier evento registrado, sin importar si el evento está activo. | Permite interpretar una nota sobre 5 junto con la cantidad de opiniones que la respaldan. |

## Visualizaciones

| Consulta | Vista | Lectura |
| --- | --- | --- |
| 1 | Barras y tabla de gasto por ciudad, más detalle paginado por usuario | La altura indica gasto. La tabla muestra gasto, tickets y órdenes sin depender del hover. El resumen del usuario abarca todas sus compras en esa ciudad. |
| 2 | Barras de recaudación y de ocupación por evento | El color indica rendimiento. El umbral, la clasificación y el número de eventos visibles son ajustables. |
| 3 | Tabla interactiva de eventos futuros y sus tickets | Ciudad y precio máximo filtran en la API. Cada fila muestra un tipo de ticket con stock. |
| 4 | Dispersión de alertas y tabla de apoyo | El eje horizontal indica días, el vertical el porcentaje vendido y el color el riesgo. El stock inicial y disponible aparecen en el hover y la tabla muestra los tipos promocionables. |

En **Gasto por ciudad → Detalle de compras**, busca usuarios por nombre, correo o RUT; selecciona la coincidencia por nombre y correo, y luego elige una ciudad donde tenga compras confirmadas. El resumen considera todas sus compras en esa ciudad y el detalle se pagina de 25 líneas. El gráfico global también incluye una tabla de gasto, tickets y órdenes.

En **Administración → Eventos**, las ciudades se eligen dentro de su región desde el catálogo existente. **＋ Otro** permite registrar una ciudad o región nueva; el servidor rechaza nombres que ya existan aunque cambie el uso de mayúsculas, tildes, espacios o símbolos. Los nombres nuevos se guardan sin espacios ni puntuación (por ejemplo, `Puerto-Nuevo` queda `PuertoNuevo`), y las listas de selección se actualizan al guardar.

En **Administración → Eventos**, busca por una parte del nombre y combina el criterio con ciudad, categoría o estado. Las categorías y los roles se presentan con mayúscula inicial en los filtros y formularios, pero conservan sus valores originales en minúsculas al consultar o guardar en la API. En **Usuarios**, selecciona **Todos los campos**, **Nombre**, **Correo** o **RUT**; la búsqueda por nombre encuentra prefijos del nombre o apellido, y correo/RUT encuentran prefijos normalizados. En la API, la búsqueda general solo interpreta la entrada como RUT si todo el texto tiene formato compatible; por ejemplo, `abc17` no se reduce al prefijo `17`. Combina la búsqueda con rol y estado. Ambas listas muestran el total coincidente y controles **Anterior/Siguiente**; al cambiar filtros vuelven a la primera página, y los controles no permiten salir del rango. Las opciones de usuario incluyen nombre, correo, RUT, rol y estado para distinguir registros similares.

La navegación principal aparece en la parte superior como una barra horizontal con iconos y un indicador claro de la vista activa. La selección se conserva aunque se vuelva a pulsar la opción activa. El botón **Actualizar datos** queda junto a esa barra. Las acciones **Crear** y **Modificar** están disponibles para usuarios; en eventos también se puede **Dar de baja**. Los cambios guardados invalidan lecturas y actualizan el panel; el caché de lectura también vence cada 60 segundos.

La aplicación fija un tema claro propio en `.streamlit/config.toml`: define el fondo, el color del texto, el acento, los bordes visibles de los campos y la superficie de la barra lateral. Los gráficos usan la misma paleta contrastada y fondos/ejes explícitos. Reinicia Streamlit después de cambiar esta configuración.

Los formularios usan calendarios para las fechas y selectores para las horas. La fecha de nacimiento permite edades de hasta 125 años y no acepta días futuros; la API aplica el mismo límite. Las fechas y horas de eventos se presentan en hora de Chile. En eventos, la capacidad es un entero positivo y aparece en el formulario principal después de la ubicación; las coordenadas son opcionales y están en un desplegable. Si se ingresan, deben completarse ambas dentro de los rangos de latitud y longitud. Los KPI globales consideran órdenes pagadas y confirmadas de todos los eventos registrados y reseñas activas asociadas a eventos registrados, aunque estén inactivos.

## Justificación de decisiones técnicas y uso de IA

- **Capas.** Los controladores convierten peticiones HTTP en llamadas a servicios. Pydantic valida los contratos, los servicios aplican las reglas y PyMongo envía los pipelines a MongoDB. Así se pueden revisar las consultas por separado de la interfaz y probar cada endpoint con Swagger.
- **Baja lógica de eventos.** `DELETE /eventos/{id}` cambia `activo` a `false`. El documento y su `ObjectId` se conservan para las órdenes y reseñas, y la recaudación histórica sigue incluyendo sus ventas. Los usuarios se desactivan y reactivan mediante PUT del campo `activo`.
- **PUT parcial.** Los campos omitidos se conservan y el servicio valida la combinación del documento existente con los cambios. Si envías `ubicacion` o `tickets_disponibles`, envía el objeto o arreglo completo. Al editar precios, `items.precio_unitario` y `items.subtotal` de órdenes existentes conservan el precio de la compra.
- **Agregaciones.** La consulta 1 comparte el filtro entre detalle y resumen mediante `$facet`, y deduplica los IDs de orden. Las consultas 2 y 4 reutilizan el cálculo de ventas confirmadas por evento. La consulta 4 omite la fecha de última venta porque el pipeline original no la devuelve. La consulta 3 descarta arreglos vacíos verificando la existencia del primer ticket.
- **Dependencias.** Se fijan las versiones de las ocho dependencias directas pedidas. `pandas` organiza las tablas y `python-dotenv` carga la configuración local. La interfaz usa `requests` y las visualizaciones usan Plotly Express.

## Pruebas manuales en Swagger

Abre [Swagger](http://localhost:8000/docs), selecciona **Try it out**, completa los datos indicados y pulsa **Execute**. Usa una base recién poblada y guarda los IDs que devuelvan los POST.

#### Usuario de prueba

```json
{
  "nombre": "Alex",
  "apellido": "Prueba",
  "rut": "12345678",
  "digito_verificador": "5",
  "correo": "demo.crud@eventify.test",
  "rol": "cliente",
  "fecha_nacimiento": "2001-06-15",
  "activo": true,
  "fecha_registro": "2026-11-10T15:00:00-03:00"
}
```

#### Evento de prueba

Para que aparezca en alertas, ajusta las fechas a tres y dos días después de la demostración, respectivamente.

```json
{
  "nombre": "Demo baja venta",
  "descripcion": "Evento creado durante la demostración",
  "categoria": "concierto",
  "fecha_evento": "2026-11-23T20:00:00-03:00",
  "fecha_fin_venta": "2026-11-22T20:00:00-03:00",
  "ubicacion": {
    "calle": "Av. Demo 100",
    "ciudad": "Concepción",
    "region": "Biobío",
    "coordenadas": {"lat": -36.8201, "lon": -73.0444},
    "capacidad": 100
  },
  "tickets_disponibles": [
    {"tipo": "General", "precio": 50000, "stock_inicial": 100, "stock_disponible": 100, "es_vip": false}
  ],
  "activo": true,
  "organizador": "Eventify Global"
}
```

### Consultas e indicadores

Haz estas pruebas antes de dar de baja el evento de demostración.

| Operación | Entrada | Verificación |
| --- | --- | --- |
| `GET /consultas/compras-usuario` | `cliente001@eventify.test`, `Santiago` | La suma de subtotales coincide con `gasto_total`. Cuenta IDs de orden únicos. Un correo inexistente devuelve `404`. |
| `GET /consultas/gasto-por-ciudad` | — | La suma del gasto de las ciudades coincide con `recaudacion_total` de los KPIs de la base de ejemplo. |
| `GET /consultas/ventas-por-evento` | Prueba `umbral=10` y `umbral=0`. | Con 10, clasifica según `porcentaje_venta`. Con 0, todos los eventos quedan como Exitoso. El orden es descendente por porcentaje. |
| `GET /consultas/ciudades` | — | Encuentra Santiago, Valparaíso, Concepción, La Serena y Temuco en la carga inicial. |
| `GET /consultas/eventos-tickets-baratos` | Concepción, `precio_max=50000` | El evento de demo queda fuera si cuesta $50.000 y aparece después del PUT a $49.000. |
| `GET /consultas/alertas-baja-venta` | — | El evento de demo a tres días, con cero ventas, figura como Crítico. El resultado incluye fecha de evento y cierre, tiempo restante, estado de venta y límite promocional; cada ticket elegible conserva su precio y stock disponible. Los umbrales de riesgo cuentan períodos de 24 horas. |
| `GET /kpis` | — | Incluye ventas pagadas y confirmadas, stock y reseñas activas de todos los eventos registrados, sin filtrar por su estado activo. |