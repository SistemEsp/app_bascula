import os
import glob
import rarfile
import requests
import pandas as pd
from sqlalchemy import create_engine
from dbfread import DBF
from dotenv import load_dotenv

# Cargar credenciales desde el archivo .env
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
BD_PASSWORD = os.getenv("BD_PASSWORD")
NOMBRE_BUCKET = "backups_bascula_relleno"

# Cadena de conexión dinámica
CADENA_CONEXION = f"postgresql+psycopg2://postgres.kdhcozdgnmwstnnpvafy:{BD_PASSWORD}@aws-0-ca-central-1.pooler.supabase.com:6543/postgres?sslmode=require"

# Rutas locales
CARPETA_RARS = r"C:\Users\ESPO\Desktop\RELLENO APP\zipArch"
CARPETA_EXTRACCION = r"C:\Users\ESPO\Desktop\RELLENO APP\zipExtraccion"
NOMBRE_DBF = "movimientos.dbf"

rarfile.UNRAR_TOOL = r"C:\Program Files\WinRAR\UnRAR.exe"


def ejecutar_sincronizacion():
    """Ejecuta el proceso completo de descompresión, carga SQL y respaldo en Storage."""
    if not all([SUPABASE_URL, SUPABASE_KEY, BD_PASSWORD]):
        print("❌ Error: Faltan variables de entorno en el archivo .env")
        return False

    print("⏳ Buscando el backup RAR más reciente...")
    try:
        lista_rars = glob.glob(os.path.join(CARPETA_RARS, "*.rar"))
        if not lista_rars:
            print("❌ No se encontraron archivos RAR.")
            return False

        ultimo_rar = max(lista_rars, key=os.path.getctime)
        nombre_rar = os.path.basename(ultimo_rar)
        print(f"📦 Archivo encontrado: {nombre_rar}")

        # Descomprimir
        print("⏳ Descomprimiendo...")
        with rarfile.RarFile(ultimo_rar, 'r') as rf:
            rf.extractall(CARPETA_EXTRACCION)
        
        ruta_dbf = os.path.join(CARPETA_EXTRACCION, "BASCULA", "DATOS", NOMBRE_DBF)
        if not os.path.exists(ruta_dbf):
            print(f"❌ No se encontró '{NOMBRE_DBF}' en: {ruta_dbf}")
            return False

        # Leer DBF y actualizar PostgreSQL
        print("⏳ Procesando registros...")
        tabla_dbf = DBF(ruta_dbf, char_decode_errors='ignore')
        df = pd.DataFrame(iter(tabla_dbf))
        df.columns = [str(col).strip().lower() for col in df.columns]

        print("⏳ Sincronizando con PostgreSQL...")
        motor = create_engine(CADENA_CONEXION)
        df.to_sql('movimientos_bascula', motor, if_exists='replace', index=False)

        # Subir respaldo a Storage
        print("⏳ Subiendo a Supabase Storage...")
        url_subida = f"{SUPABASE_URL}/storage/v1/object/{NOMBRE_BUCKET}/{nombre_rar}"
        headers = {
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/x-rar-compressed",
            "x-upsert": "true"
        }
        
        with open(ultimo_rar, 'rb') as f:
            res = requests.post(url_subida, headers=headers, data=f)
            
        if res.status_code == 200:
            print("🚀 Sincronización y respaldo exitosos.")
            return True
        else:
            print(f"❌ Error en Storage ({res.status_code}): {res.text}")
            return False

    except Exception as e:
        print(f"❌ Error durante la ejecución: {e}")
        return False


if __name__ == '__main__':
    os.makedirs(CARPETA_EXTRACCION, exist_ok=True)
    ejecutar_sincronizacion()