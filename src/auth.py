import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


def obtener_cliente_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def iniciar_sesion(email: str, password: str):
    """Autentica al usuario contra Supabase Auth."""
    try:
        supabase = obtener_cliente_supabase()
        respuesta = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        return respuesta.user, None
    except Exception as e:
        return None, str(e)


def cerrar_sesion():
    """Cierra la sesión activa."""
    try:
        supabase = obtener_cliente_supabase()
        supabase.auth.sign_out()
    except Exception:
        pass


def obtener_rol_usuario(usuario) -> str:
    """
    Extrae el rol del usuario desde la metadata de Supabase Auth.
    Si no está definido, asigna por defecto 'supervisor' (Solo Lectura).
    """
    if not usuario:
        return "supervisor"
    
    metadata = getattr(usuario, 'user_metadata', {}) or {}
    return metadata.get('role', 'supervisor')