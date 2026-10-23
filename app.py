import streamlit as st
import pandas as pd
import io
from datetime import datetime, timedelta
from src.auth import iniciar_sesion, cerrar_sesion, obtener_rol_usuario
from src.data_queries import cargar_datos_movimientos, obtener_catalogo_placas
from src.sync_engine import ejecutar_sincronizacion
from src.reports import generar_pdf_pesajes

st.set_page_config(page_title="Control Báscula", page_icon="🚛", layout="wide")

if "usuario" not in st.session_state:
    st.session_state["usuario"] = None

# ==========================================
# PANTALLA DE LOGIN
# ==========================================
def mostrar_login():
    c = st.empty()
    with c.container():
        st.markdown("### 🔐 Acceso al Sistema - Control de Pesajes")
        with st.form("form_login"):
            email = st.text_input("Correo Electrónico")
            password = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Ingresar"):
                if not email or not password:
                    st.warning("Ingrese credenciales.")
                else:
                    with st.spinner("Verificando..."):
                        usuario, error = iniciar_sesion(email, password)
                        if error:
                            st.error(f"Error: {error}")
                        else:
                            st.session_state["usuario"] = usuario
                            c.empty()
                            st.rerun()

# ==========================================
# DASHBOARD HISTÓRICO
# ==========================================
def vista_dashboard(df):
    st.title("📊 Dashboard Operativo")

    if df.empty:
        st.warning("No hay registros en las fechas seleccionadas.")
        return

    completados = df[df['estado'] == 'COMPLETADO']
    en_planta = df[df['estado'] == 'EN PLANTA']
    
    total_ton = completados['peso_neto'].sum() / 1000 if not completados.empty else 0.0
    
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📦 Total Tiquetes", f"{len(df):,}")
    c2.metric("⚖️ Toneladas Netas", f"{total_ton:,.2f} TN")
    c3.metric("🚛 Vehículos", f"{df['placavehi'].nunique():,}")
    c4.metric("⚠️ En Planta", f"{len(en_planta):,}")

    st.markdown("---")

    col_chart1, col_chart2 = st.columns([1, 1])
    with col_chart1:
        st.subheader("📈 Actividad Diaria (Tiquetes)")
        st.bar_chart(df['fechaentra'].value_counts())

    with col_chart2:
        st.subheader("🏢 Top Organizaciones (TN)")
        if not completados.empty:
            top_org = completados.groupby('provclie')['peso_neto'].sum().sort_values(ascending=False).head(5) / 1000
            st.bar_chart(top_org)

# ==========================================
# EXPLORADOR Y TRAZABILIDAD (Filtros y Excel)
# ==========================================
# Asegúrate de agregar esta importación al principio de app.py:

def vista_reportes(df, catalogo_placas):
    st.title("📄 Trazabilidad y Reportes")

    if df.empty:
        st.info("Utilice el panel lateral para seleccionar un rango de fechas con datos.")
        return

    # Motor de Filtros
    with st.expander("🔍 Buscador Avanzado", expanded=True):
        f1, f2, f3 = st.columns(3)
        with f1:
            placa_sel = st.selectbox("🚛 Placa", ["Todas"] + catalogo_placas)
        with f2:
            orgs = ["Todas"] + sorted([o for o in df['provclie'].unique() if o])
            org_sel = st.selectbox("🏢 Organización / Cliente", orgs)
        with f3:
            prods = ["Todos"] + sorted([p for p in df['producto'].unique() if p])
            prod_sel = st.selectbox("📦 Producto", prods)

        f4, f5, f6 = st.columns(3)
        with f4:
            origenes = ["Todos"] + sorted([o for o in df['origen'].unique() if o])
            ori_sel = st.selectbox("📍 Origen", origenes)
        with f5:
            estados = ["Todos", "COMPLETADO", "EN PLANTA"]
            estado_sel = st.selectbox("📌 Estado", estados)
        with f6:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🧹 Limpiar Búsqueda", use_container_width=True):
                st.rerun()

    # Aplicar filtros
    df_f = df.copy()
    if placa_sel != "Todas": df_f = df_f[df_f['placavehi'] == placa_sel]
    if org_sel != "Todas": df_f = df_f[df_f['provclie'] == org_sel]
    if prod_sel != "Todos": df_f = df_f[df_f['producto'] == prod_sel]
    if ori_sel != "Todos": df_f = df_f[df_f['origen'] == ori_sel]
    if estado_sel != "Todos": df_f = df_f[df_f['estado'] == estado_sel]

    st.markdown(f"**Registros encontrados:** `{len(df_f)}`")

    # Formateo visual y ordenamiento de columnas
    df_display = df_f.copy()
    if not df_display.empty:
        # Guardamos un respaldo numérico puro del peso neto para sumar en el PDF
        df_display['Peso Neto (Num)'] = df_display['peso_neto'] 
        
        df_display['peso_neto'] = df_display['peso_neto'].apply(lambda x: f"{x:,.0f} kg" if pd.notnull(x) else "PENDIENTE")
        df_display['pesoentra'] = df_display['pesoentra'].apply(lambda x: f"{x:,.0f} kg" if pd.notnull(x) else "")
        df_display['pesosalida'] = df_display['pesosalida'].apply(lambda x: f"{x:,.0f} kg" if pd.notnull(x) and x > 0 else "")
        
        columnas_nombres = {
            "tiquete": "Tiquete",
            "estado": "Estado",
            "fechaentra": "Fecha Ingreso",
            "horaentra": "Hora Ing.",
            "horasalida": "Hora Sal.",
            "placavehi": "Placa",
            "provclie": "Organización / Cliente",
            "conductor": "Conductor",
            "producto": "Producto / Material",
            "origen": "Origen",
            "destino": "Destino",
            "pesoentra": "Peso Entrada",
            "pesosalida": "Peso Salida",
            "peso_neto": "Peso Neto",
            "Peso Neto (Num)": "Peso Neto (Num)" # Columna oculta técnica
        }
        
        df_display = df_display[[c for c in columnas_nombres.keys() if c in df_display.columns]]
        df_display = df_display.rename(columns=columnas_nombres)

    # Botones de Descarga (Ahora con PDF)
    c_csv, c_excel, c_pdf, _ = st.columns([2, 2, 2, 4])
    if not df_f.empty:
        with c_csv:
            csv_data = df_display.drop(columns=['Peso Neto (Num)'], errors='ignore').to_csv(index=False).encode('utf-8')
            st.download_button("⬇️ Descargar CSV", data=csv_data, file_name="pesajes.csv", mime="text/csv")
        
        with c_excel:
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine='openpyxl') as writer:
                df_display.drop(columns=['Peso Neto (Num)'], errors='ignore').to_excel(writer, index=False, sheet_name='Reporte')
            st.download_button("📥 Descargar Excel", data=buf.getvalue(), file_name="pesajes.xlsx", mime="application/vnd.ms-excel")
            
        with c_pdf:
            # Resumen de filtros para el PDF
            texto_filtros = f"Placa: {placa_sel} | Cliente: {org_sel} | Producto: {prod_sel} | Estado: {estado_sel}"
            pdf_bytes = generar_pdf_pesajes(df_display, titulo_filtros=texto_filtros)
            st.download_button("📄 Generar PDF", data=pdf_bytes, file_name="reporte_oficial.pdf", mime="application/pdf")

    st.dataframe(df_display.drop(columns=['Peso Neto (Num)'], errors='ignore'), use_container_width=True, hide_index=True)
# ==========================================
# RUTEO
# ==========================================
if st.session_state["usuario"] is None:
    mostrar_login()
else:
    rol = obtener_rol_usuario(st.session_state["usuario"])
    
    st.sidebar.title("🚛 Control de Pesaje")
    st.sidebar.subheader("📅 Rango de Fechas")
    
    hoy = datetime.now().date()
    f_inicio = st.sidebar.date_input("Desde", hoy - timedelta(days=7))
    f_fin = st.sidebar.date_input("Hasta", hoy)

    st.sidebar.markdown("---")
    menu = ["📊 Dashboard", "📄 Reportes y Trazabilidad"]
    if rol == "admin":
        menu.append("⚙️ Sincronización Manual")
    
    seleccion = st.sidebar.radio("Navegación", menu)
    
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Refrescar Datos SQL", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    if st.sidebar.button("🚪 Cerrar Sesión", use_container_width=True):
        cerrar_sesion()
        st.session_state["usuario"] = None
        st.rerun()

    with st.spinner("Cargando datos operativos..."):
        df_base = cargar_datos_movimientos(f_inicio, f_fin)
        catalogo_placas = obtener_catalogo_placas()

    if seleccion == "📊 Dashboard":
        vista_dashboard(df_base)
    elif seleccion == "📄 Reportes y Trazabilidad":
        vista_reportes(df_base, catalogo_placas)
    elif seleccion == "⚙️ Sincronización Manual":
        st.title("⚙️ Administración")
        if st.button("🚀 Forzar Sincronización", type="primary"):
            with st.spinner("Sincronizando FoxPro..."):
                if ejecutar_sincronizacion():
                    st.success("Sincronizado correctamente.")
                    st.cache_data.clear()
                else:
                    st.error("Error en sincronización.")