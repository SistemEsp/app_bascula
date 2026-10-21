import streamlit as st
from src.auth import iniciar_sesion, cerrar_sesion
from src.data_queries import cargar_datos_movimientos

st.set_page_config(
    page_title="Control Báscula - Relleno Sanitario",
    page_icon="🚛",
    layout="wide"
)

if "usuario" not in st.session_state:
    st.session_state["usuario"] = None


def mostrar_login():
    st.markdown("### 🔐 Iniciar Sesión - Control de Báscula")
    
    with st.form("form_login"):
        email = st.text_input("Correo Electrónico", placeholder="usuario@ejemplo.com")
        password = st.text_input("Contraseña", type="password")
        boton_submit = st.form_submit_button("Ingresar")

        if boton_submit:
            if not email or not password:
                st.warning("Por favor completa ambos campos.")
            else:
                usuario, error = iniciar_sesion(email, password)
                if error:
                    st.error(f"Error de autenticación: {error}")
                else:
                    st.session_state["usuario"] = usuario
                    st.success("¡Inicio de sesión exitoso!")
                    st.rerun()


def mostrar_dashboard_principal():
    # Barra Lateral
    st.sidebar.title("🚛 Menú Báscula")
    st.sidebar.write(f"**Usuario:** {st.session_state['usuario'].email}")
    
    if st.sidebar.button("🔄 Recargar Datos"):
        st.cache_data.clear()
        st.rerun()
        
    if st.sidebar.button("Cerrar Sesión"):
        cerrar_sesion()
        st.session_state["usuario"] = None
        st.rerun()

    # Encabezado Principal
    st.title("📊 Panel de Control y Monitoreo de Datos")
    
    # Cargar Datos
    with st.spinner("Cargando registros de la base de datos..."):
        df = cargar_datos_movimientos()

    if df.empty:
        st.warning("No hay registros disponibles en la base de datos.")
        return

    # --- SECCIÓN DE KPIS ---
    total_registros = len(df)
    
    # Cálculo de tonelaje o peso neto si existen las columnas
    if 'pesoentra' in df.columns and 'pesosalida' in df.columns:
        peso_total_kg = (df['pesoentra'] - df['pesosalida']).abs().sum()
        toneladas_totales = peso_total_kg / 1000
    else:
        toneladas_totales = 0

    vehiculos_unicos = df['placavehi'].nunique() if 'placavehi' in df.columns else 0

    col1, col2, col3 = st.columns(3)
    col1.metric("📦 Total de Movimientos", f"{total_registros:,}")
    col2.metric("⚖️ Toneladas Procesadas", f"{toneladas_totales:,.2f} TN")
    col3.metric("🚛 Vehículos Únicos", f"{vehiculos_unicos:,}")

    st.markdown("---")

    # --- SECCIÓN DE GRÁFICOS Y TABLA ---
    col_grafico, col_tabla = st.columns([1, 1])

    with col_grafico:
        st.subheader("📈 Top Productos Ingresados")
        if 'producto' in df.columns:
            top_productos = df['producto'].value_counts().head(7)
            st.bar_chart(top_productos)
        else:
            st.info("Columna 'producto' no encontrada.")

    with col_tabla:
        st.subheader("📄 Últimos Registros")
        columnas_visibles = [c for c in ['tiquete', 'fechaentra', 'placavehi', 'producto', 'pesoentra'] if c in df.columns]
        if columnas_visibles:
            st.dataframe(df[columnas_visibles].head(10), use_container_width=True)
        else:
            st.dataframe(df.head(10), use_container_width=True)


# Ruteo de pantalla
if st.session_state["usuario"] is None:
    mostrar_login()
else:
    mostrar_dashboard_principal()