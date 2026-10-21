import streamlit as st
from src.auth import iniciar_sesion, cerrar_sesion

st.set_page_config(
    page_title="Control Báscula - Relleno Sanitario",
    page_icon="🚛",
    layout="wide"
)

# Inicializar estado de sesión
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
    st.sidebar.title("🚛 Menú Báscula")
    st.sidebar.write(f"**Usuario:** {st.session_state['usuario'].email}")
    
    if st.sidebar.button("Cerrar Sesión"):
        cerrar_sesion()
        st.session_state["usuario"] = None
        st.rerun()

    st.title("📊 Panel de Control y Monitoreo")
    st.info("Bienvenido a la plataforma. La autenticación está activa y protegida.")


# Ruteo de pantalla
if st.session_state["usuario"] is None:
    mostrar_login()
else:
    mostrar_dashboard_principal()