import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

BD_PASSWORD = os.getenv("BD_PASSWORD")
CADENA_CONEXION = f"postgresql+psycopg2://postgres.kdhcozdgnmwstnnpvafy:{BD_PASSWORD}@aws-0-ca-central-1.pooler.supabase.com:6543/postgres?sslmode=require"

def auditar_esquema():
    print("🔍 Conectando a Supabase para auditoría...\n")
    try:
        engine = create_engine(CADENA_CONEXION)
        with engine.connect() as conn:
            # 1. Extraer todas las columnas de la tabla
            query_cols = text("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'movimientos_bascula';
            """)
            columnas = conn.execute(query_cols).fetchall()
            
            nombres_columnas = [col[0] for col in columnas]
            print("--- LISTA COMPLETA DE COLUMNAS (62 aprox) ---")
            print(", ".join(nombres_columnas))
            print("\n")
            
            # 2. Buscar columnas específicas de trazabilidad
            esperadas = ['origen', 'destino', 'observa', 'observacion', 'fechaentra', 'horaentra', 'horasalida', 'fecha']
            encontradas = [c for c in nombres_columnas if any(esp in c for esp in esperadas)]
            
            print("--- COLUMNAS CLAVE ENCONTRADAS PARA TRAZABILIDAD Y FECHAS ---")
            for c in encontradas:
                print(f"- {c}")
            print("\n")
            
            # 3. Ver formato de muestra (1 solo registro)
            query_sample = text("SELECT * FROM movimientos_bascula LIMIT 1;")
            muestra = conn.execute(query_sample).fetchone()
            
            print("--- FORMATO REAL DE LOS DATOS (MUESTRA DE 1 REGISTRO) ---")
            if muestra:
                for nombre, valor in zip(nombres_columnas, muestra):
                    if nombre in encontradas:
                        print(f"{nombre}: {valor} (Tipo: {type(valor).__name__})")
            else:
                print("No hay registros para mostrar formato.")
                
    except Exception as e:
        print(f"❌ Error en la auditoría: {e}")

if __name__ == '__main__':
    auditar_esquema()