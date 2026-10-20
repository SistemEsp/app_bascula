import os
import glob
import rarfile
import requests
import pandas as pd
from sqlalchemy import create_engine
from dbfread import DBF

# --- 1. CONFIGURACIÓN GENERAL ---
# Conexión a PostgreSQL en Supabase
cadena_conexion = "postgresql+psycopg2://postgres.kdhcozdgnmwstnnpvafy:RellenoEspo2060@aws-0-ca-central-1.pooler.supabase.com:6543/postgres?sslmode=require"

# API de Supabase Storage
supabase_url = "https://kdhcozdgnmwstnnpvafy.supabase.co"
supabase_key = "sb_secret_LnfjQfouL4dLrLjzFXJ0Ww__7TznwLh"  # Service role key
nombre_bucket = "backups_bascula_relleno"

# Rutas locales del sistema
carpeta_rars = r"C:\Users\ESPO\Desktop\RELLENO APP\zipArch"
carpeta_extraccion = r"C:\Users\ESPO\Desktop\RELLENO APP\zipExtraccion"
nombre_dbf = "movimientos.dbf"

# Motor de descompresión WinRAR
rarfile.UNRAR_TOOL = r"C:\Program Files\WinRAR\UnRAR.exe"


def procesar_y_sincronizar():
    print("⏳ Buscando el backup RAR más reciente...")
    
    try:
        # 1. Identificar el archivo .rar más reciente
        lista_rars = glob.glob(os.path.join(carpeta_rars, "*.rar"))
        if not lista_rars:
            print("❌ No se encontraron archivos RAR en la carpeta especificada.")
            return

        ultimo_rar = max(lista_rars, key=os.path.getctime)
        nombre_rar = os.path.basename(ultimo_rar)
        print(f"📦 Archivo encontrado: {nombre_rar}")

        # 2. Descomprimir el archivo RAR
        print("⏳ Descomprimiendo archivo RAR...")
        with rarfile.RarFile(ultimo_rar, 'r') as rf:
            rf.extractall(carpeta_extraccion)
        
        # Ruta interna del archivo dentro del paquete extraído
        ruta_dbf_extraido = os.path.join(carpeta_extraccion, "BASCULA", "DATOS", nombre_dbf)
        
        if not os.path.exists(ruta_dbf_extraido):
            print(f"❌ No se encontró '{nombre_dbf}' en la ruta: {ruta_dbf_extraido}")
            return

        # 3. Leer la tabla DBF y sincronizar registros en la base de datos
        print("⏳ Leyendo registros de FoxPro (DBF)...")
        tabla_dbf = DBF(ruta_dbf_extraido, char_decode_errors='ignore')
        df = pd.DataFrame(iter(tabla_dbf))
        df.columns = [str(col).strip().lower() for col in df.columns]
        print(f"✅ Se procesaron {len(df)} registros.")
        
        print("⏳ Actualizando tabla 'movimientos_bascula' en Supabase...")
        motor = create_engine(cadena_conexion)
        df.to_sql('movimientos_bascula', motor, if_exists='replace', index=False)
        print("🚀 ¡Base de datos SQL actualizada exitosamente!")

        # 4. Subir el archivo .rar comprimido a Supabase Storage
        print("⏳ Subiendo respaldo RAR a Supabase Storage...")
        url_subida = f"{supabase_url}/storage/v1/object/{nombre_bucket}/{nombre_rar}"
        encabezados = {
            "Authorization": f"Bearer {supabase_key}",
            "apikey": supabase_key,
            "Content-Type": "application/x-rar-compressed",
            "x-upsert": "true"
        }
        
        with open(ultimo_rar, 'rb') as f:
            respuesta = requests.post(url_subida, headers=encabezados, data=f)
            
        if respuesta.status_code == 200:
            print(f"📦 ¡Backup '{nombre_rar}' guardado en el bucket '{nombre_bucket}'!")
            print("🎉 ¡Sincronización de datos y respaldo en la nube completados al 100%!")
        else:
            print(f"❌ Error al subir a Storage (Código {respuesta.status_code}): {respuesta.text}")

    except Exception as e:
        print(f"\n❌ Error durante la ejecución: {e}")


if __name__ == '__main__':
    os.makedirs(carpeta_extraccion, exist_ok=True)
    procesar_y_sincronizar()