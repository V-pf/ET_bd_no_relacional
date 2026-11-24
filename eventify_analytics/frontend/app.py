"""Dashboard y administración de Eventify. Todos los datos pasan por HTTP."""
import math
import os
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
API_URL = os.getenv("API_URL", "http://localhost:8000/api/v1").rstrip("/")
CHILE = ZoneInfo("America/Santiago")
PALETA = {"principal": "#075985", "Exitoso": "#166534", "Por Mejorar": "#854D0E",
          "Crítico": "#991B1B", "Alto": "#854D0E"}
CATEGORIAS = ["concierto", "festival", "teatro", "conferencia"]
ROLES = ["cliente", "administrador"]
TAMANO_PAGINA = 50
TAMANO_DETALLE_COMPRAS = 25
TICKET_BASE = {"tipo": "General", "precio": 25000, "stock_inicial": 100,
               "stock_disponible": 100, "es_vip": False}


class ErrorAPI(Exception):
    """Mensaje de la API o de transporte que se puede mostrar al usuario."""


ETIQUETAS_VALIDACION = {
    "nombre": "Nombre",
    "apellido": "Apellido",
    "rut": "RUT",
    "digito_verificador": "Dígito verificador",
    "correo": "Correo",
    "rol": "Rol",
    "fecha_nacimiento": "Fecha de nacimiento",
    "fecha_registro": "Fecha de registro",
    "nombre_evento": "Nombre del evento",
    "organizador": "Organizador",
    "categoria": "Categoría",
    "descripcion": "Descripción",
    "fecha_evento": "Fecha y hora del evento",
    "fecha_fin_venta": "Cierre de venta",
    "ubicacion": "Ubicación",
    "calle": "Calle y número",
    "ciudad": "Ciudad",
    "region": "Región",
    "capacidad": "Capacidad del recinto",
    "coordenadas": "Coordenadas",
    "lat": "Latitud",
    "lon": "Longitud",
    "tickets_disponibles": "Tipos de ticket",
    "tipo": "Tipo de ticket",
    "precio": "Precio",
    "stock_inicial": "Stock inicial",
    "stock_disponible": "Stock disponible",
    "es_vip": "Opción VIP",
    "activo": "Estado",
}


def _campo_validacion(ubicacion: list) -> str:
    partes = [parte for parte in ubicacion if parte not in {"body", "query", "path"}]
    etiquetas = []
    for parte in partes:
        if isinstance(parte, int):
            if etiquetas and etiquetas[-1] == "Tipos de ticket":
                etiquetas[-1] = f"Ticket {parte + 1}"
            continue
        etiquetas.append(ETIQUETAS_VALIDACION.get(str(parte), str(parte).replace("_", " ").capitalize()))
    return " · ".join(etiquetas) or "Datos ingresados"


def _mensaje_validacion(error: dict) -> str:
    tipo = error.get("type", "")
    contexto = error.get("ctx") or {}
    mensaje = error.get("msg", "Revisa el valor ingresado.")
    ubicacion = error.get("loc", [])
    ultimo_campo = next((parte for parte in reversed(ubicacion) if isinstance(parte, str)), "")

    if tipo == "missing":
        return "Completa este campo."
    if tipo == "greater_than_equal":
        return f"Ingresa un valor igual o mayor que {contexto.get('ge', 'el mínimo permitido')}."
    if tipo == "less_than_equal":
        return f"Ingresa un valor igual o menor que {contexto.get('le', 'el máximo permitido')}."
    if tipo == "greater_than":
        return f"Ingresa un valor mayor que {contexto.get('gt', 'el mínimo permitido')}."
    if tipo == "less_than":
        return f"Ingresa un valor menor que {contexto.get('lt', 'el máximo permitido')}."
    if tipo == "string_too_short":
        return "Ingresa un texto más largo."
    if tipo == "string_too_long":
        return "Acorta el texto para que quepa en este campo."
    if tipo == "extra_forbidden":
        return "Quita este dato y vuelve a guardar."
    if tipo == "string_pattern_mismatch":
        return {
            "rut": "Ingresa el RUT sin puntos ni guion (7 u 8 dígitos).",
            "digito_verificador": "Ingresa el dígito verificador: un número o K.",
            "correo": "Usa un correo con formato nombre@dominio.cl.",
        }.get(ultimo_campo, "Revisa el formato requerido para este campo.")
    if tipo == "value_error":
        return mensaje.removeprefix("Value error, ")
    if tipo in {"int_type", "float_type", "int_parsing", "float_parsing", "numeric_type"}:
        return "Ingresa un número válido."
    if tipo in {"bool_type", "bool_parsing"}:
        return "Selecciona una opción válida."
    if tipo in {
        "datetime_type", "datetime_parsing", "datetime_from_date_parsing",
        "date_parsing", "date_from_datetime_parsing",
    }:
        return "Selecciona una fecha y hora válidas."
    if tipo == "literal_error":
        return "Selecciona una de las opciones disponibles."
    return mensaje


def formatear_error_api(detalle, metodo: str) -> str:
    """Traduce validaciones técnicas en indicaciones ligadas al campo afectado."""
    if isinstance(detalle, list):
        errores = []
        for error in detalle:
            campo = _campo_validacion(error.get("loc", []))
            errores.append(f"{campo}: {_mensaje_validacion(error)}")
        titulo = "No se pudo guardar. Corrige estos datos:" if metodo in {"POST", "PUT"} else "Revisa estos datos:"
        return titulo + "\n" + "\n".join(f"• {error}" for error in errores)

    mensajes = {
        "Ya existe un usuario con ese RUT.": "Ese RUT ya está registrado. Busca al usuario existente o ingresa un RUT distinto.",
        "Ya existe un usuario con ese correo.": "Ese correo ya está registrado. Usa otro correo o modifica el usuario existente.",
        "El dígito verificador no corresponde al RUT ingresado.": "El dígito verificador no coincide. Revisa el RUT completo.",
        "El fin de venta debe ser anterior o igual a la fecha del evento.": "Ajusta el cierre de venta para que sea antes o al mismo momento del evento.",
        "El registro cambió durante la edición. Recarga y vuelve a intentarlo.": "El registro cambió mientras lo editabas. Recarga la lista y vuelve a intentarlo.",
    }
    return mensajes.get(str(detalle), str(detalle))


def llamar_api(metodo: str, ruta: str, **opciones):
    """Centraliza tiempos de espera y convierte los errores de FastAPI en texto."""
    try:
        respuesta = requests.request(metodo, f"{API_URL}/{ruta}", timeout=(3, 10), **opciones)
    except requests.RequestException as error:
        raise ErrorAPI(f"La API no responde en {urlsplit(API_URL).netloc}.") from error

    try:
        datos = respuesta.json()
    except ValueError as error:
        raise ErrorAPI(f"La API devolvió una respuesta inesperada (HTTP {respuesta.status_code}).") from error

    if not respuesta.ok:
        detalle = datos.get("detail", "Error desconocido.") if isinstance(datos, dict) else str(datos)
        detalle = formatear_error_api(detalle, metodo)
        if respuesta.status_code in {400, 404, 409, 422}:
            raise ErrorAPI(detalle)
        raise ErrorAPI(f"HTTP {respuesta.status_code} · {detalle}")
    return datos


@st.cache_data(show_spinner=False, ttl=60)
def leer(ruta: str, **filtros):
    """Mantiene las lecturas hasta una actualización manual o por TTL."""
    return llamar_api("GET", ruta, params=filtros)


def clp(valor: float | None) -> str:
    if valor is None:
        return "Sin datos"
    return f"${valor:,.0f}".replace(",", ".")


def decimal_cl(valor: float) -> str:
    return f"{valor:.2f}".replace(".", ",")


def fecha_chile(valor: str) -> str:
    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    return fecha.astimezone(CHILE).strftime("%d/%m/%Y %H:%M")


def fecha_hora_local(valor: str | None, defecto: datetime) -> datetime:
    """Convierte un instante guardado a hora local para mostrarlo en el formulario."""
    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00")) if valor else defecto
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(CHILE)


def fecha_hora_iso_chile(dia: date, hora: time) -> str:
    """Serializa la hora seleccionada con su zona para que la API la normalice a UTC."""
    return datetime.combine(dia, hora, tzinfo=CHILE).isoformat(timespec="seconds")


def fecha_calendario(valor: str | None) -> date | None:
    """Conserva la fecha de nacimiento como fecha de calendario, sin desplazarla por zona."""
    return date.fromisoformat(valor[:10]) if valor else None


def fecha_nacimiento_iso(dia: date | None) -> str | None:
    """Guarda la fecha de nacimiento a medianoche UTC sin alterar el día elegido."""
    return datetime.combine(dia, time.min, tzinfo=timezone.utc).isoformat(timespec="seconds") if dia else None


def fecha_nacimiento_formulario_iso(dia: date | None, original: str | None) -> str | None:
    if original and dia == fecha_calendario(original):
        return original
    return fecha_nacimiento_iso(dia)


def fecha_hora_formulario_iso(dia: date, hora: time, original: str | None, defecto: datetime) -> str:
    if original:
        local = fecha_hora_local(original, defecto)
        hora_visible = local.time().replace(second=0, microsecond=0)
        if dia == local.date() and hora == hora_visible:
            return original
    return fecha_hora_iso_chile(dia, hora)


def mostrar_kpis() -> None:
    kpis = leer("kpis")
    ventas, ticket, satisfaccion = (
        kpis["ventas_globales"], kpis["ticket_promedio"], kpis["satisfaccion"],
    )
    primera, segunda, tercera = st.columns(3)
    with primera:
        st.metric("Recaudación total", clp(ventas["recaudacion_total"]), help=ventas["descripcion"])
        st.caption(
            f"Porcentaje histórico de entradas vendidas · eventos registrados · "
            f"{decimal_cl(ventas['ocupacion_porcentaje'])}%"
        )
    with segunda:
        st.metric("Ticket promedio", clp(ticket["valor"]), help=ticket["descripcion"])
        st.caption("Por orden pagada y confirmada")
    with tercera:
        valor = satisfaccion["valor"]
        st.metric("Satisfacción", f"{decimal_cl(valor)} / 5" if valor is not None else "Sin datos",
                  help=satisfaccion["descripcion"])
        st.caption(f"{satisfaccion['total_resenas']} reseñas activas")


def mostrar_momento_actualizacion() -> None:
    actualizado = st.session_state.get("ultima_actualizacion_datos")
    if actualizado is not None:
        texto = actualizado.astimezone(CHILE).strftime("%d/%m/%Y %H:%M:%S")
        st.caption(f"Última actualización manual: {texto} (hora de Chile).")


def mostrar_grafico(figura, eje_clp: str | None = None) -> None:
    """Comparte estilo y separadores chilenos entre todas las visualizaciones."""
    figura.update_layout(
        separators=",.", legend_title_text="", margin=dict(l=24, r=24, t=64, b=28),
        paper_bgcolor="#F5F7FA", plot_bgcolor="#FFFFFF",
        font=dict(family="sans-serif", color="#1B2733"),
        hoverlabel=dict(namelength=-1, bgcolor="#142B3C", bordercolor="#142B3C",
                        font=dict(color="#FFFFFF")),
    )
    figura.update_xaxes(gridcolor="#D7E0E8", zerolinecolor="#8291A0",
                        tickfont=dict(color="#334155"), title_font=dict(color="#334155"))
    figura.update_yaxes(gridcolor="#D7E0E8", zerolinecolor="#8291A0",
                        tickfont=dict(color="#334155"), title_font=dict(color="#334155"))
    if eje_clp == "x":
        figura.update_xaxes(tickprefix="$", tickformat=",.0f")
    if eje_clp == "y":
        figura.update_yaxes(tickprefix="$", tickformat=",.0f")
    st.plotly_chart(figura, use_container_width=True)


def gasto_ciudades() -> None:
    st.header("Compras y gasto por ciudad")
    datos = leer("consultas/gasto-por-ciudad")
    if datos:
        figura = px.bar(
            pd.DataFrame(datos), x="ciudad", y="gasto_total",
            hover_data={"gasto_total": False, "tickets_comprados": True, "cantidad_ordenes": True},
            labels={"ciudad": "Ciudad", "gasto_total": "Gasto total (CLP)",
                    "tickets_comprados": "Tickets", "cantidad_ordenes": "Órdenes"},
            title="Gasto total por ciudad", color_discrete_sequence=[PALETA["principal"]],
        )
        figura.update_traces(
            hovertemplate="<b>%{x}</b><br>Gasto: $%{y:,.0f}<br>Tickets: %{customdata[0]}"
                          "<br>Órdenes: %{customdata[1]}<extra></extra>",
        )
        mostrar_grafico(figura, "y")
        st.dataframe([
            {"Ciudad": fila["ciudad"], "Gasto total": clp(fila["gasto_total"]),
             "Tickets": fila["tickets_comprados"], "Órdenes": fila["cantidad_ordenes"]}
            for fila in datos
        ], hide_index=True, use_container_width=True)
    else:
        st.info("Todavía no hay compras pagadas y confirmadas.")
    with st.expander("Detalle de compras"):
        detalle_compras_usuario()


def filtros_usuario(clave: str) -> dict:
    filtros = {}
    for columna, (campo, etiqueta) in zip(st.columns(4), (
        ("nombre", "Nombre"), ("apellido", "Apellido"), ("correo", "Correo"), ("rut", "RUT"),
    )):
        valor = columna.text_input(etiqueta, key=f"{clave}_{campo}", max_chars=150).strip()
        if valor:
            filtros[campo] = valor
    return filtros


def detalle_compras_usuario() -> None:
    with st.form("buscar_usuario_gasto"):
        filtros = filtros_usuario("gasto")
        buscar_enviado = st.form_submit_button("Buscar")
    if buscar_enviado:
        st.session_state["filtros_usuario_gasto"] = filtros
        st.session_state["version_busqueda_usuario_gasto"] = (
            st.session_state.get("version_busqueda_usuario_gasto", 0) + 1
        )
        st.session_state.pop("consulta_compras_usuario", None)
        st.session_state["pagina_detalle_compras"] = 1

    filtros = st.session_state.get("filtros_usuario_gasto", {})
    if not filtros:
        return
    total_usuarios = leer("usuarios/conteo", **filtros)["total"]
    if not total_usuarios:
        st.info("No se encontraron usuarios.")
        return
    pagina_usuarios = controles_paginacion(
        "usuarios_detalle_gasto", total_usuarios, tuple(filtros.items()),
        nombre_registros="coincidencias",
    )
    usuarios = leer(
        "usuarios", skip=(pagina_usuarios - 1) * TAMANO_PAGINA,
        limit=TAMANO_PAGINA, **filtros,
    )
    if not usuarios:
        st.info("No se encontraron usuarios.")
        return

    opciones = {usuario["id"]: usuario for usuario in usuarios}
    version = st.session_state.get("version_busqueda_usuario_gasto", 0)
    usuario_id = st.selectbox(
        "Usuario", list(opciones),
        format_func=lambda id_usuario: (
            f"{opciones[id_usuario]['nombre']} {opciones[id_usuario]['apellido']} · "
            f"{opciones[id_usuario]['correo']}"
        ),
        key=f"usuario_detalle_gasto_{version}_{pagina_usuarios}",
    )
    ciudades = leer(f"consultas/usuarios/{usuario_id}/ciudades-con-compras")
    if not ciudades:
        st.info("No hay compras confirmadas para este usuario.")
        return

    with st.form(f"seleccionar_ciudad_compras_{usuario_id}"):
        ciudad = st.selectbox("Ciudad", ciudades, key=f"ciudad_compras_{usuario_id}")
        consultar = st.form_submit_button("Consultar compras")
    if consultar:
        st.session_state["consulta_compras_usuario"] = {"usuario_id": usuario_id, "ciudad": ciudad}
        st.session_state["pagina_detalle_compras"] = 1

    consulta = st.session_state.get("consulta_compras_usuario", {})
    if consulta.get("usuario_id") != usuario_id:
        return

    ruta = f"consultas/usuarios/{usuario_id}/compras-por-ciudad"
    resumen_consulta = leer(ruta, ciudad=consulta["ciudad"], skip=0, limit=1)
    pagina = controles_paginacion(
        "detalle_compras", resumen_consulta["total_detalle"], (usuario_id, consulta["ciudad"]),
        tamano_pagina=TAMANO_DETALLE_COMPRAS, nombre_registros="líneas de compra",
    )
    resultado = leer(
        ruta, ciudad=consulta["ciudad"], skip=(pagina - 1) * TAMANO_DETALLE_COMPRAS,
        limit=TAMANO_DETALLE_COMPRAS,
    )

    resumen = resumen_consulta["resumen"]
    st.write(f"Gasto {clp(resumen['gasto_total'])} · {resumen['tickets_comprados']} tickets"
             f" · {resumen['cantidad_ordenes']} órdenes")
    if not resultado["detalle"]:
        st.info("No hay compras confirmadas en esta ciudad.")
        return
    st.dataframe([
        {"Evento": fila["nombre_evento"], "Fecha (Chile)": fecha_chile(fila["fecha_compra"]),
         "Ticket": fila["tipo_ticket"], "Cantidad": fila["cantidad"],
         "Precio unitario": clp(fila["precio_unitario"]), "Subtotal": clp(fila["subtotal"])}
        for fila in resultado["detalle"]
    ], hide_index=True, use_container_width=True)


def ventas_eventos() -> None:
    st.header("Ventas y ocupación por evento")
    umbral = st.slider("Umbral para clasificar como Exitoso (%)", 0, 100, 10)
    datos = leer("consultas/ventas-por-evento", umbral=umbral)
    if not datos:
        st.info("Todavía no hay eventos registrados.")
        return
    tabla = pd.DataFrame(datos)
    exitosos = int((tabla["rendimiento"] == "Exitoso").sum())
    st.caption(f"Total del reporte · {exitosos} Exitoso · {len(tabla) - exitosos} Por Mejorar")
    filtros = st.columns(2)
    grupo = filtros[0].selectbox("Rendimiento", ["Todos", "Exitoso", "Por Mejorar"])
    limite = filtros[1].selectbox(
        "Eventos más ocupados a mostrar", [5, 10, 20, 50, "Todos"], index=1,
        format_func=lambda cantidad: f"{cantidad} eventos" if cantidad != "Todos" else cantidad,
    )
    if grupo != "Todos":
        tabla = tabla[tabla["rendimiento"] == grupo]
    if limite != "Todos":
        tabla = tabla.head(limite)
    if tabla.empty:
        st.info("No hay eventos con esa clasificación.")
        return

    # Ciudad y fecha distinguen eventos diferentes que comparten el mismo nombre.
    tabla = tabla.copy()
    nombres_repetidos = tabla["nombre"].duplicated(keep=False)
    tabla["evento"] = tabla["nombre"]
    tabla.loc[nombres_repetidos, "evento"] = tabla.loc[nombres_repetidos].apply(
        lambda fila: f"{fila['nombre']} · {fila['ciudad']} · {fecha_chile(fila['fecha_evento'])}",
        axis=1,
    )
    opciones = dict(
        data_frame=tabla, y="evento", orientation="h", color="rendimiento",
        color_discrete_map=PALETA,
        labels={"evento": "Evento", "total_recaudado": "Recaudación (CLP)",
                "porcentaje_venta": "Ocupación (%)", "rendimiento": "Rendimiento"},
        category_orders={"evento": tabla["evento"].tolist()},
    )
    recaudacion = px.bar(x="total_recaudado", title="Recaudación por evento", **opciones)
    recaudacion.update_traces(hovertemplate="<b>%{y}</b><br>Recaudación: $%{x:,.0f}<extra></extra>")
    ocupacion = px.bar(x="porcentaje_venta", title="Ocupación sobre stock inicial", **opciones)
    ocupacion.add_vline(x=umbral, line_dash="dash", line_color=PALETA["principal"])
    ocupacion.update_xaxes(ticksuffix="%")
    ocupacion.update_traces(hovertemplate="<b>%{y}</b><br>Ocupación: %{x:.2f}%<extra></extra>")
    for figura in (recaudacion, ocupacion):
        figura.update_yaxes(autorange="reversed", title=None)
        figura.update_layout(height=max(340, 26 * len(tabla) + 140))
    izquierda, derecha = st.columns(2)
    with izquierda:
        mostrar_grafico(recaudacion, "x")
    with derecha:
        mostrar_grafico(ocupacion)


def tickets_futuros() -> None:
    st.header("Tickets disponibles en eventos futuros")
    ciudades = leer("consultas/ciudades")
    if not ciudades:
        st.info("No hay ciudades registradas.")
        return
    ciudad = st.selectbox("Ciudad", ciudades, key="ciudad_tickets")
    precio_max = st.slider("Mostrar tickets por debajo de este precio (CLP)", 0, 300000, 50000, 1000)
    datos = leer("consultas/eventos-tickets-baratos", ciudad=ciudad, precio_max=precio_max)
    filas = [
        {"Evento": evento["nombre"], "Fecha (Chile)": fecha_chile(evento["fecha_evento"]),
         "Ticket": ticket["tipo"], "Precio (CLP)": clp(ticket["precio"]),
         "Stock": ticket["stock_disponible"]}
        for evento in datos for ticket in evento["tickets_disponibles"]
    ]
    if not filas:
        st.info(f"No hay tickets con stock en {ciudad} por debajo de {clp(precio_max)}.")
        return
    st.caption(f"{len(datos)} eventos · {len(filas)} tipos de ticket disponibles")
    st.dataframe(filas, hide_index=True, use_container_width=True)


def alertas() -> None:
    st.header("Alertas de baja venta")
    datos = leer("consultas/alertas-baja-venta")
    if not datos:
        st.info("No hay eventos próximos en riesgo crítico o alto.")
        return
    tabla = pd.DataFrame(datos)
    columna_promocion = f"Tickets promocionables (≤ {clp(datos[0]['limite_precio_promocion'])})"
    tabla["fecha_evento_chile"] = tabla["fecha_evento"].map(fecha_chile)
    figura = px.scatter(
        tabla, x="dias_para_evento", y="porcentaje_vendido", color="nivel_riesgo",
        custom_data=["nombre", "ciudad", "direccion", "fecha_evento_chile", "ingresos",
                     "tickets_vendidos", "stock_inicial_total"],
        labels={"dias_para_evento": "Días para el evento", "porcentaje_vendido": "Tickets vendidos (%)",
                "nivel_riesgo": "Nivel de riesgo"},
        color_discrete_map=PALETA, title="Cercanía del evento y porcentaje vendido",
    )
    figura.update_traces(
        marker=dict(size=12, opacity=0.78, line=dict(color="#FFFFFF", width=1.2)),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}"
                      "<br>Fecha (Chile): %{customdata[3]} · %{x} días"
                      "<br>Vendido: %{y:.2f}%<br>Ingresos: $%{customdata[4]:,.0f}"
                      "<br>Tickets vendidos: %{customdata[5]}"
                      "<br>Stock inicial: %{customdata[6]}<extra></extra>",
    )
    figura.update_yaxes(ticksuffix="%")
    mostrar_grafico(figura)
    st.dataframe([
        {"Evento": fila["nombre"], "Ciudad": fila["ciudad"], "Riesgo": fila["nivel_riesgo"],
         "Lugar": fila.get("direccion") or "—",
         "Fecha del evento (Chile)": fecha_chile(fila["fecha_evento"]),
         "Tiempo restante": _tiempo_restante(fila["horas_para_evento"]),
         "% vendido": decimal_cl(fila["porcentaje_vendido"]),
         "Cierre de venta (Chile)": fecha_chile(fila["fecha_fin_venta"]),
         "Estado de venta": "Abierta" if fila["venta_abierta"] else "Cerrada",
         "Ingresos": clp(fila["ingresos"]), "Stock inicial": fila["stock_inicial_total"],
         "Stock disponible": fila["stock_disponible_total"],
         columna_promocion: "; ".join(
             f"{t['tipo']} · {clp(t['precio'])} · disp. {t['stock_disponible']}"
             for t in fila["tickets_promocionables"]
         ) or "—"}
        for fila in datos
    ], hide_index=True, use_container_width=True)


def _tiempo_restante(horas: int | float) -> str:
    horas = int(horas)
    dias, horas_dia = divmod(horas, 24)
    if dias:
        return f"{dias} d {horas_dia} h" if horas_dia else f"{dias} d"
    return f"{horas_dia} h"


def validar_tickets_formulario(tickets: list[dict]) -> str | None:
    """Impide enviar filas vacías o incompletas desde el editor dinámico."""
    if not tickets:
        return "Agrega al menos un tipo de ticket antes de guardar el evento."

    campos_numericos = {
        "precio": "Precio",
        "stock_inicial": "Stock inicial",
        "stock_disponible": "Stock disponible",
    }
    for indice, ticket in enumerate(tickets, start=1):
        prefijo = f"Ticket {indice}: "
        numeros = {}
        tipo = ticket.get("tipo")
        if not isinstance(tipo, str) or not tipo.strip():
            return prefijo + "completa el tipo o elimina la fila."

        for campo, etiqueta in campos_numericos.items():
            valor = ticket.get(campo)
            if isinstance(valor, bool) or valor is None:
                return prefijo + f"completa {etiqueta.lower()} o elimina la fila."
            try:
                numero = float(valor)
            except (TypeError, ValueError):
                return prefijo + f"ingresa un valor válido en {etiqueta.lower()}."
            if not math.isfinite(numero) or numero < 0:
                return prefijo + f"ingresa un valor válido en {etiqueta.lower()}."
            if campo != "precio" and not numero.is_integer():
                return prefijo + f"{etiqueta.lower()} debe ser un número entero."
            numeros[campo] = numero

        if numeros["stock_disponible"] > numeros["stock_inicial"]:
            return prefijo + "el stock disponible no puede superar el stock inicial."
        if not isinstance(ticket.get("es_vip"), bool):
            return prefijo + "define si el ticket es VIP o elimina la fila."

    return None


def formulario_usuario(datos: dict, inicio_formulario: datetime) -> dict:
    """Precarga los valores existentes para que un cambio no borre otros campos."""
    st.markdown("### Datos personales")
    primera, segunda = st.columns(2)
    nombre = primera.text_input("Nombre", datos.get("nombre", ""))
    apellido = segunda.text_input("Apellido", datos.get("apellido", ""))
    rut = primera.text_input("RUT (sin puntos ni guion)", datos.get("rut", ""), max_chars=8)
    digito = segunda.text_input(
        "Dígito verificador", datos.get("digito_verificador", ""), max_chars=1,
        help="Ingresa un número o K.",
    ).upper()
    nacimiento_original = datos.get("fecha_nacimiento")
    nacimiento_actual = fecha_calendario(nacimiento_original)
    hoy = date.today()
    try:
        fecha_minima_nacimiento = hoy.replace(year=hoy.year - 125)
    except ValueError:
        fecha_minima_nacimiento = hoy.replace(year=hoy.year - 125, day=28)
    nacimiento = primera.date_input(
        "Fecha de nacimiento", value=nacimiento_actual, format="DD/MM/YYYY",
        min_value=fecha_minima_nacimiento, max_value=hoy,
        help="La fecha debe estar entre los últimos 125 años y hoy.",
    )

    st.markdown("### Cuenta")
    primera, segunda = st.columns(2)
    correo = primera.text_input("Correo", datos.get("correo", ""))
    rol = segunda.selectbox(
        "Rol", ROLES, index=ROLES.index(datos.get("rol", ROLES[0])),
        format_func=lambda valor: valor.title(),
    )
    registro_actual = fecha_hora_local(
        datos.get("fecha_registro"), inicio_formulario.astimezone(CHILE),
    )
    with st.expander("Campos avanzados · fecha de registro"):
        st.caption("La fecha se guarda con zona horaria de Chile.")
        primera, segunda = st.columns(2)
        registro_dia = primera.date_input(
            "Fecha de registro", value=registro_actual.date(), format="DD/MM/YYYY",
        )
        registro_hora = segunda.time_input("Hora de registro", value=registro_actual.time().replace(second=0, microsecond=0))
    return {
        "nombre": nombre,
        "apellido": apellido,
        "rut": rut,
        "digito_verificador": digito,
        "correo": correo,
        "rol": rol,
        "fecha_nacimiento": fecha_nacimiento_formulario_iso(nacimiento, nacimiento_original),
        "fecha_registro": fecha_hora_formulario_iso(
            registro_dia, registro_hora, datos.get("fecha_registro"), registro_actual,
        ),
        "activo": datos.get("activo", True),
    }


def formulario_ubicacion_evento(datos: dict, clave: str) -> dict:
    ubicacion = datos.get("ubicacion", {})
    catalogo = leer("eventos/catalogo-ubicaciones")
    regiones_por_key = {}
    for fila in catalogo:
        regiones_por_key.setdefault(fila["region_key"], fila["region"])
    regiones = sorted(regiones_por_key.values(), key=str.casefold)
    regiones_key = {region: clave for clave, region in regiones_por_key.items()}
    region_actual = ubicacion.get("region", "")
    region_opciones = ["Selecciona una región", *regiones, "＋ Otro"]
    region_predeterminada = region_actual if region_actual in regiones else (
        "＋ Otro" if region_actual else "Selecciona una región"
    )

    st.markdown("### Ciudad y región")
    region_seleccionada = st.selectbox(
        "Región", region_opciones, index=region_opciones.index(region_predeterminada),
        key=f"region_evento_{clave}",
    )
    region_nueva = region_seleccionada == "＋ Otro"
    if region_nueva:
        region = st.text_input(
            "Nueva región", value=region_actual if region_actual not in regiones else "",
            key=f"region_nueva_evento_{clave}",
        )
        region_key = ""
    elif region_seleccionada == "Selecciona una región":
        region = ""
        region_key = ""
    else:
        region = region_seleccionada
        region_key = regiones_key[region]

    ciudades_region = [
        fila["ciudad"] for fila in catalogo
        if region_key and fila["region_key"] == region_key
    ]
    ciudad_actual = ubicacion.get("ciudad", "")
    if region_nueva:
        st.selectbox("Ciudad", ["＋ Otro"], disabled=True, key=f"ciudad_evento_{clave}_nueva_region")
        ciudad = st.text_input("Nueva ciudad", value="", key=f"ciudad_nueva_evento_{clave}")
        ciudad_nueva = True
    elif region:
        ciudad_opciones = ["Selecciona una ciudad", *ciudades_region, "＋ Otro"]
        ciudad_predeterminada = ciudad_actual if ciudad_actual in ciudades_region else "Selecciona una ciudad"
        ciudad_seleccionada = st.selectbox(
            "Ciudad", ciudad_opciones, index=ciudad_opciones.index(ciudad_predeterminada),
            key=f"ciudad_evento_{clave}_{region_key}",
        )
        ciudad_nueva = ciudad_seleccionada == "＋ Otro"
        ciudad = st.text_input(
            "Nueva ciudad", value="", disabled=not ciudad_nueva,
            key=f"ciudad_nueva_evento_{clave}_{region_key}",
        ) if ciudad_nueva else ciudad_seleccionada
    else:
        st.selectbox("Ciudad", ["Selecciona una región"], disabled=True, key=f"ciudad_evento_{clave}_sin_region")
        ciudad = ""
        ciudad_nueva = False

    return {
        "ciudad": ciudad,
        "region": region,
        "ciudad_nueva": ciudad_nueva,
        "region_nueva": region_nueva,
    }


def formulario_evento(datos: dict, inicio_formulario: datetime, ubicacion_seleccionada: dict) -> dict:
    ubicacion = datos.get("ubicacion", {})
    coordenadas = ubicacion.get("coordenadas") or {}
    futura = inicio_formulario.astimezone(CHILE).replace(hour=20, minute=0, second=0, microsecond=0)
    futura += timedelta(days=5)
    categoria = datos.get("categoria", CATEGORIAS[0])

    st.markdown("### Información del evento")
    primera, segunda = st.columns(2)
    nombre = primera.text_input("Nombre del evento", datos.get("nombre", ""))
    organizador = segunda.text_input("Organizador", datos.get("organizador", ""))
    categoria = primera.selectbox(
        "Categoría", CATEGORIAS, index=CATEGORIAS.index(categoria),
        format_func=lambda valor: valor.title(),
    )
    activo = segunda.checkbox("Evento activo", value=datos.get("activo", True))
    descripcion = st.text_area("Descripción", datos.get("descripcion", ""))

    evento_actual = fecha_hora_local(datos.get("fecha_evento"), futura)
    fin_venta_actual = fecha_hora_local(
        datos.get("fecha_fin_venta"), futura - timedelta(days=1),
    )
    st.markdown("### Fecha y hora")
    st.caption("Las horas se muestran y se guardan en hora de Chile.")
    primera, segunda = st.columns(2)
    with primera:
        evento_dia = st.date_input(
            "Día del evento", value=evento_actual.date(), format="DD/MM/YYYY",
        )
        evento_hora = st.time_input(
            "Hora del evento", value=evento_actual.time().replace(second=0, microsecond=0),
        )
    with segunda:
        fin_venta_dia = st.date_input(
            "Último día de venta", value=fin_venta_actual.date(), format="DD/MM/YYYY",
        )
        fin_venta_hora = st.time_input(
            "Hora de cierre de venta", value=fin_venta_actual.time().replace(second=0, microsecond=0),
        )

    st.markdown("### Ubicación")
    calle = st.text_input("Calle y número", ubicacion.get("calle", ""))
    capacidad = ubicacion.get("capacidad", 100)
    capacidad = st.number_input(
        "Capacidad del recinto", min_value=1, value=int(capacidad), step=1,
        help="Número entero de personas.",
    )
    latitud = coordenadas.get("lat")
    longitud = coordenadas.get("lon")
    with st.expander("Coordenadas opcionales"):
        primera, segunda = st.columns(2)
        latitud = primera.number_input(
            "Latitud", min_value=-90.0, max_value=90.0,
            value=float(latitud) if latitud is not None else None,
            format="%.6f", step=0.0001,
        )
        longitud = segunda.number_input(
            "Longitud", min_value=-180.0, max_value=180.0,
            value=float(longitud) if longitud is not None else None,
            format="%.6f", step=0.0001,
        )

    campos = {
        "nombre": nombre,
        "organizador": organizador,
        "categoria": categoria,
        "activo": activo,
        "descripcion": descripcion,
        "fecha_evento": fecha_hora_formulario_iso(
            evento_dia, evento_hora, datos.get("fecha_evento"), futura,
        ),
        "fecha_fin_venta": fecha_hora_formulario_iso(
            fin_venta_dia, fin_venta_hora, datos.get("fecha_fin_venta"), futura - timedelta(days=1),
        ),
        "ubicacion": {
            "calle": calle,
            **ubicacion_seleccionada,
            "capacidad": capacidad,
            "coordenadas": None if latitud is None and longitud is None else {
                "lat": latitud, "lon": longitud,
            },
        },
    }
    st.markdown("### Tipos de ticket")
    st.caption("Agrega o elimina filas con el editor. Los cambios de precio se aplican al catálogo del evento.")
    tickets = st.data_editor(
        pd.DataFrame(datos.get("tickets_disponibles", [TICKET_BASE])),
        num_rows="dynamic", hide_index=True, use_container_width=True,
        column_config={
            "tipo": st.column_config.TextColumn("Tipo", required=True),
            "precio": st.column_config.NumberColumn("Precio (CLP)", min_value=0, required=True),
            "stock_inicial": st.column_config.NumberColumn("Stock inicial", min_value=0, required=True),
            "stock_disponible": st.column_config.NumberColumn("Stock disponible", min_value=0, required=True),
            "es_vip": st.column_config.CheckboxColumn("VIP", default=False, required=True),
        },
    )
    campos["tickets_disponibles"] = tickets.astype(object).where(tickets.notna(), None).to_dict("records")
    return campos


def renovar_formularios() -> None:
    """Reinicia widgets y mantiene las fechas por defecto estables entre envíos."""
    st.session_state["revision_form"] = st.session_state.get("revision_form", 0) + 1
    st.session_state["inicio_formulario"] = datetime.now(timezone.utc)


def guardar(metodo: str, ruta: str, datos: dict | None = None) -> None:
    resultado = llamar_api(metodo, ruta, **({"json": datos} if datos is not None else {}))
    acciones = {"POST": "Registro creado", "PUT": "Registro actualizado", "DELETE": "Registro dado de baja"}
    st.session_state["aviso"] = f"{acciones[metodo]} · {resultado['nombre']}"
    renovar_formularios()
    leer.clear()
    st.session_state["actualizacion_pendiente"] = True
    st.rerun()


def selector_segmentado(
    etiqueta: str,
    opciones: list[str],
    predeterminado: str,
    clave: str,
    *,
    formato=None,
    visibilidad: str = "visible",
) -> str:
    """Evita que un segundo clic deje sin selección el control segmentado."""
    ultima_clave = f"{clave}_ultima_seleccion"
    if clave in st.session_state and st.session_state[clave] not in opciones:
        anterior = st.session_state.get(ultima_clave, predeterminado)
        st.session_state[clave] = anterior if anterior in opciones else predeterminado

    seleccion = st.segmented_control(
        etiqueta, opciones, default=predeterminado, format_func=formato, key=clave,
        label_visibility=visibilidad,
    )
    if seleccion in opciones:
        st.session_state[ultima_clave] = seleccion
        return seleccion
    return st.session_state.get(ultima_clave, predeterminado)


def controles_paginacion(
    entidad: str,
    total: int,
    firma_filtros: tuple,
    tamano_pagina: int = TAMANO_PAGINA,
    nombre_registros: str | None = None,
) -> int:
    """Limita siempre la página al rango válido para el total filtrado actual."""
    firma_key = f"firma_filtros_{entidad}"
    pagina_key = f"pagina_{entidad}"
    if st.session_state.get(firma_key) != firma_filtros:
        st.session_state[firma_key] = firma_filtros
        st.session_state[pagina_key] = 1

    paginas = max(1, (total + tamano_pagina - 1) // tamano_pagina)
    pagina = min(max(1, st.session_state.get(pagina_key, 1)), paginas)
    anterior, indicador, siguiente = st.columns([1, 2, 1])
    with anterior:
        ir_anterior = st.button(
            "← Anterior", disabled=pagina <= 1, key=f"pagina_{entidad}_anterior",
        )
    with siguiente:
        ir_siguiente = st.button(
            "Siguiente →", disabled=pagina >= paginas, key=f"pagina_{entidad}_siguiente",
        )

    if ir_anterior:
        pagina -= 1
    elif ir_siguiente:
        pagina += 1
    pagina = min(max(1, pagina), paginas)
    st.session_state[pagina_key] = pagina
    with indicador:
        etiqueta = nombre_registros or ("eventos" if entidad == "eventos" else "usuarios")
        st.caption(f"{total} {etiqueta} · Página {pagina} de {paginas}")
    return pagina


def administrar_entidad(entidad: str) -> None:
    es_evento = entidad == "eventos"
    actividad = st.selectbox("Filtrar por estado", ["Todos", "Activos", "Inactivos"], key=f"estado_{entidad}")
    filtros = {} if actividad == "Todos" else {"activo": actividad == "Activos"}

    if es_evento:
        primera, segunda, tercera, cuarta = st.columns(4)
        nombre = primera.text_input("Buscar evento por nombre", placeholder="Ej.: Festival de verano")
        fecha = cuarta.date_input("Fecha del evento (Chile)", value=None, format="DD/MM/YYYY",
                                  key="fecha_admin_eventos")
        if fecha:
            filtros["fecha"] = fecha.isoformat()
        ciudades = ["Todas"] + leer("consultas/ciudades")
        ciudad = segunda.selectbox("Ciudad", ciudades, key="ciudad_admin_eventos")
        categoria = tercera.selectbox(
            "Categoría", ["Todas", *CATEGORIAS], key="categoria_admin_eventos",
            format_func=lambda valor: valor.title(),
        )
        nombre = nombre.strip()
        if nombre:
            filtros["nombre"] = nombre
        if ciudad != "Todas":
            filtros["ciudad"] = ciudad
        if categoria != "Todas":
            filtros["categoria"] = categoria

        total = leer("eventos/conteo", **filtros)["total"]
        firma_filtros = (actividad, nombre.casefold(), ciudad, categoria, fecha)
        pagina = controles_paginacion(entidad, total, firma_filtros)
        registros = leer(entidad, skip=(pagina - 1) * TAMANO_PAGINA, limit=TAMANO_PAGINA, **filtros)
    else:
        filtros.update(filtros_usuario("admin_usuarios"))
        rol = st.selectbox(
            "Rol", ["Todos", *ROLES], key="rol_admin_usuarios",
            format_func=lambda valor: valor.title(),
        )
        if rol != "Todos":
            filtros["rol"] = rol
        total = leer("usuarios/conteo", **filtros)["total"]
        pagina = controles_paginacion(
            entidad, total, tuple(filtros.items()),
        )
        registros = leer(entidad, skip=(pagina - 1) * TAMANO_PAGINA, limit=TAMANO_PAGINA, **filtros)

    if registros:
        if es_evento:
            st.dataframe([
                {"Evento": fila["nombre"], "Estado": "Activo" if fila["activo"] else "Inactivo",
                 "Ciudad": fila["ubicacion"]["ciudad"], "Categoría": fila["categoria"].title(),
                 "Fecha": fecha_chile(fila["fecha_evento"])}
                for fila in registros
            ], hide_index=True, use_container_width=True)
        else:
            ids_pagina = [fila["id"] for fila in registros]
            tabla_usuarios = pd.DataFrame(
                [
                    {
                        "Nombre": f"{fila['nombre']} {fila['apellido']}",
                        "RUT": f"{fila['rut']}-{fila['digito_verificador']}",
                        "Correo": fila["correo"],
                        "Rol": fila["rol"].title(),
                        "Estado": "Activo" if fila["activo"] else "Inactivo",
                        "Activo": bool(fila["activo"]),
                    }
                    for fila in registros
                ],
                index=ids_pagina,
            )
            tabla_usuarios.index.name = "id"
            clave_editor = f"estado_usuarios_{pagina}_{hash(tuple(ids_pagina))}"
            cambios_estado = st.data_editor(
                tabla_usuarios,
                key=clave_editor,
                hide_index=True,
                use_container_width=True,
                disabled=["Nombre", "RUT", "Correo", "Rol", "Estado"],
                column_config={
                    "Activo": st.column_config.CheckboxColumn("Activo", default=True),
                },
            )
            activos_originales = {fila["id"]: bool(fila["activo"]) for fila in registros}
            cambios_pendientes = [
                (usuario_id, bool(fila["Activo"]))
                for usuario_id, fila in cambios_estado.iterrows()
                if bool(fila["Activo"]) != activos_originales[usuario_id]
            ]
            if st.button(
                "Guardar estados", key=f"guardar_estados_{clave_editor}",
                disabled=not cambios_pendientes,
            ):
                guardados = 0
                try:
                    for usuario_id, activo in cambios_pendientes:
                        llamar_api("PUT", f"usuarios/{usuario_id}", json={"activo": activo})
                        guardados += 1
                except ErrorAPI as error:
                    leer.clear()
                    st.session_state["aviso_error"] = (
                        f"Se guardaron {guardados} de {len(cambios_pendientes)} cambios. {error}"
                    )
                else:
                    st.session_state["aviso"] = (
                        f"Estado actualizado para {guardados} usuario(s)."
                    )
                leer.clear()
                st.session_state["actualizacion_pendiente"] = True
                st.rerun()
    else:
        st.info("No hay eventos que coincidan con esos filtros." if es_evento
                else "No hay registros en esta página con ese filtro.")

    accion = selector_segmentado(
        "Acción", ["Crear", "Modificar", *(["Dar de baja"] if es_evento else [])], "Crear",
        clave=f"accion_{entidad}",
    )
    revision = st.session_state.get("revision_form", 0)
    if accion == "Crear":
        registro = {}
    else:
        if not registros:
            return
        if es_evento:
            etiquetas = {
                fila["id"]: f"{fila['nombre']} · {fila['ubicacion']['ciudad']} · "
                            f"{fecha_chile(fila['fecha_evento'])}"
                for fila in registros
            }
        else:
            etiquetas = {
                fila["id"]: (
                    f"{fila['nombre']} {fila['apellido']} · {fila['correo']} · "
                    f"RUT {fila['rut']}-{fila['digito_verificador']} · "
                    f"{fila['rol'].title()} · {'Activo' if fila['activo'] else 'Inactivo'}"
                )
                for fila in registros
            }
        elegido = st.selectbox("Selecciona un registro de esta página", list(etiquetas),
                               format_func=etiquetas.__getitem__, key=f"elegir_{entidad}")
        registro = leer(f"{entidad}/{elegido}")

    ruta = f"{entidad}/{registro['id']}" if registro else entidad
    clave = f"form_{entidad}_{accion}_{registro.get('id', 'nuevo')}_{revision}"
    ubicacion_seleccionada = None
    if es_evento and accion != "Dar de baja":
        clave_ubicacion = f"{accion}_{registro.get('id', 'nuevo')}_{revision}"
        ubicacion_seleccionada = formulario_ubicacion_evento(registro, clave_ubicacion)
    with st.form(clave):
        if accion == "Dar de baja":
            confirma = st.checkbox(f"Confirmo la baja de {registro['nombre']}")
            if st.form_submit_button("Dar de baja"):
                if confirma:
                    guardar("DELETE", ruta)
                else:
                    st.error("Marca la confirmación para dar de baja el registro.")
            return
        if es_evento:
            datos = formulario_evento(
                registro, st.session_state["inicio_formulario"], ubicacion_seleccionada,
            )
        else:
            datos = formulario_usuario(registro, st.session_state["inicio_formulario"])
        if st.form_submit_button("Guardar"):
            error_tickets = validar_tickets_formulario(datos["tickets_disponibles"]) if es_evento else None
            if error_tickets:
                st.error(error_tickets)
            elif es_evento and not datos["ubicacion"]["ciudad"].strip():
                st.error("Selecciona una ciudad existente o completa el campo de ciudad nueva.")
            elif es_evento and not datos["ubicacion"]["region"].strip():
                st.error("Selecciona una región existente o completa el campo de región nueva.")
            elif es_evento and datos["ubicacion"]["coordenadas"] is not None and (
                datos["ubicacion"]["coordenadas"]["lat"] is None
                or datos["ubicacion"]["coordenadas"]["lon"] is None
            ):
                st.error("Completa latitud y longitud, o deja ambas coordenadas vacías.")
            elif not es_evento and not datos["fecha_nacimiento"]:
                st.error("Selecciona la fecha de nacimiento antes de guardar.")
            elif accion == "Crear":
                guardar("POST", ruta, datos)
            else:
                cambios = {}
                for campo, valor in datos.items():
                    if campo == "ubicacion":
                        intenta_crear = valor["ciudad_nueva"] or valor["region_nueva"]
                        ubicacion_comparable = {
                            nombre: dato for nombre, dato in valor.items()
                            if nombre not in {"ciudad_nueva", "region_nueva"}
                        }
                        if intenta_crear or ubicacion_comparable != registro[campo]:
                            cambios[campo] = valor
                    elif valor != registro[campo]:
                        cambios[campo] = valor
                if cambios:
                    guardar("PUT", ruta, cambios)
                else:
                    st.info("No hay cambios para guardar.")


def administracion() -> None:
    st.header("Administración")
    tabs = st.tabs(["Eventos", "Usuarios"])
    for tab, entidad in zip(tabs, ("eventos", "usuarios")):
        with tab:
            try:
                administrar_entidad(entidad)
            except ErrorAPI as error:
                st.error(str(error))


def main() -> None:
    st.set_page_config(page_title="Eventify Analytics", page_icon="🎟️", layout="wide")
    st.session_state.setdefault("inicio_formulario", datetime.now(timezone.utc))
    st.session_state.setdefault("actualizacion_pendiente", True)
    st.title("🎟️ Eventify Analytics")
    st.caption("Eventify Global · Ventas, disponibilidad y administración")

    vistas = {
        "Gasto por ciudad": ("📍 Gasto por ciudad", gasto_ciudades),
        "Ventas por evento": ("📊 Ventas por evento", ventas_eventos),
        "Tickets futuros": ("🎟️ Tickets futuros", tickets_futuros),
        "Alertas de baja venta": ("⚠️ Alertas de baja venta", alertas),
        "Administración": ("🛠️ Administración", administracion),
    }
    navegacion, actualizacion = st.columns([5, 1])
    with navegacion:
        seccion = selector_segmentado(
            "Sección", list(vistas), "Gasto por ciudad", "seccion_principal",
            formato=lambda clave: vistas[clave][0], visibilidad="collapsed",
        )
    with actualizacion:
        actualizar = st.button(
            "⟳ Actualizar datos", help="Consulta MongoDB de nuevo ahora.",
            use_container_width=True,
        )
    if actualizar:
        leer.clear()
        st.session_state["actualizacion_pendiente"] = True
    st.divider()
    if aviso := st.session_state.pop("aviso", None):
        st.success(aviso)
    if aviso_error := st.session_state.pop("aviso_error", None):
        st.error(aviso_error)
    try:
        mostrar_kpis()
        vistas[seccion][1]()
        if st.session_state.get("actualizacion_pendiente"):
            st.session_state["ultima_actualizacion_datos"] = datetime.now(timezone.utc)
            st.session_state["actualizacion_pendiente"] = False
        mostrar_momento_actualizacion()
    except ErrorAPI as error:
        st.error(str(error))


if __name__ == "__main__":
    main()
