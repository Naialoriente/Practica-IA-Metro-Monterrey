import pandas as pd
import streamlit as st
import grafo
from astar import a_star, ids_por_nombre, velocidad_maxima
from costes import aplicar_recargos_grafo

estaciones_datos = grafo.cargar_estaciones()
conexiones = grafo.cargar_conexiones()
grafo_base = grafo.construir_grafo(estaciones_datos, conexiones)
v_max = velocidad_maxima(estaciones_datos, conexiones)

nombres = list(dict.fromkeys(e["nombre"] for e in estaciones_datos.values()))
dias_semana = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

st.set_page_config(page_title="Metrorrey", page_icon="🚇", layout="centered")


def calcular_ruta(origen, destino, dia_semana, hora, accesible):
    origenes = ids_por_nombre(estaciones_datos, origen)
    destinos = ids_por_nombre(estaciones_datos, destino)
    hora_str = hora.strftime("%H:%M") if hora is not None else None
    red_ajustada = aplicar_recargos_grafo(
        grafo=grafo_base,
        estaciones=estaciones_datos,
        dia_semana=dia_semana,
        hora=hora_str,
        ruta_accesible=accesible,
    )
    camino, minutos = a_star(estaciones_datos, red_ajustada, origenes, destinos, v_max)
    return camino, minutos, red_ajustada


st.title("🚇 Metrorrey")
col1, col2 = st.columns(2)
with col1:
    origen = st.selectbox("Origen", nombres)
with col2:
    destino = st.selectbox("Destino", nombres)

accesible = st.checkbox("Necesito ruta accesible")

col_dia, col_hora = st.columns(2)
with col_dia:
    dia_semana = st.selectbox("Día de la semana", dias_semana)
with col_hora:
    hora = st.time_input("Hora del trayecto")

st.caption("La hora punta en días laborables puede aumentar el tiempo del trayecto.")
st.divider()

if st.button("Calcular ruta"):
    if origen == destino:
        st.error("❌ El origen y destino coinciden. Cambia alguna de las dos estaciones.")
    else:
        camino, minutos, red_ajustada = calcular_ruta(origen, destino, dia_semana, hora, accesible)

        colores = {"1": "🟡", "2": "🟢", "3": "🔴"}
        if camino is None:
            st.error("No se ha encontrado ruta.")
        else:
            for id_nodo in camino:
                fila = estaciones_datos[id_nodo]
                nombre = fila["nombre"]
                linea = str(fila["linea"]).strip()
                icono = colores.get(linea, "⚪")
                st.markdown(f"{icono} **{nombre}** (línea {linea})")

            st.divider()
            transbordos = 0
            for i in range(len(camino) - 1):
                if estaciones_datos[camino[i]]["nombre"] == estaciones_datos[camino[i + 1]]["nombre"]:
                    transbordos += 1

            c1, c2, c3 = st.columns(3)
            c1.metric("Tiempo total", f"{minutos:.1f} min")
            c2.metric("Estaciones", len(camino) - transbordos)
            c3.metric("Transbordos", transbordos)

            puntos_mapa = [
                {
                    "lat": float(estaciones_datos[id_nodo]["latitud"]),
                    "lon": float(estaciones_datos[id_nodo]["longitud"]),
                }
                for id_nodo in camino
            ]
            st.subheader("Mapa de la ruta")
            st.map(pd.DataFrame(puntos_mapa))

            with st.expander("Ver detalles del trayecto"):
                for i in range(len(camino) - 1):
                    a = estaciones_datos[camino[i]]
                    b = estaciones_datos[camino[i + 1]]
                    if a["nombre"] == b["nombre"]:
                        st.write("Transbordo en", a["nombre"], ": línea", a["linea"], "→ línea", b["linea"])
                    else:
                        for destino_id, mins in red_ajustada[camino[i]]:
                            if destino_id == camino[i + 1]:
                                st.write(
                                    "Línea",
                                    a["linea"],
                                    ":",
                                    a["nombre"],
                                    "→",
                                    b["nombre"],
                                    f"({mins:.1f} min)",
                                )
# streamlit run gui.py