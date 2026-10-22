import os
import pandas as pd
from sqlalchemy import create_engine, text
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BD_PASSWORD = os.getenv("BD_PASSWORD")
CADENA_CONEXION = f"postgresql+psycopg2://postgres.kdhcozdgnmwstnnpvafy:{BD_PASSWORD}@aws-0-ca-central-1.pooler.supabase.com:6543/postgres?sslmode=require"

@st.cache_data(ttl=300)
def obtener_catalogo_placas():
    """Consulta rápida solo para extraer el historial de placas para el autocompletado."""
    try:
        engine = create_engine(CADENA_CONEXION)
        query = "SELECT DISTINCT placavehi FROM movimientos_bascula WHERE placavehi IS NOT NULL ORDER BY placavehi;"
        df = pd.read_sql(text(query), engine)
        return df['placavehi'].dropna().tolist()
    except Exception as e:
        return []

@st.cache_data(ttl=300)
def cargar_datos_movimientos(fecha_inicio, fecha_fin):
    """
    Descarga únicamente el rango de fechas solicitado con los campos exactos de trazabilidad.
    """
    try:
        engine = create_engine(CADENA_CONEXION)
        
        columnas = [
            "tiquete", "fechaentra", "horaentra", "fechasali", "horasalida",
            "placavehi", "producto", "provclie", "origen", "destino", "observacio",
            "pesoentra", "pesosalida"
        ]
        cols_sql = ", ".join(columnas)
        
        query = f"""
            SELECT {cols_sql} 
            FROM movimientos_bascula 
            WHERE fechaentra BETWEEN :f_inicio AND :f_fin
            ORDER BY fechaentra DESC, horaentra DESC;
        """
        
        df = pd.read_sql(text(query), engine, params={"f_inicio": fecha_inicio, "f_fin": fecha_fin})

        if df.empty:
            return pd.DataFrame()

        # Limpieza y formato de Fechas (Garantizar YYYY-MM-DD)
        df['fechaentra'] = pd.to_datetime(df['fechaentra']).dt.strftime('%Y-%m-%d')
        df['fechasali'] = pd.to_datetime(df['fechasali']).dt.strftime('%Y-%m-%d')
        
        # Tipos numéricos
        df['pesoentra'] = pd.to_numeric(df['pesoentra'], errors='coerce')
        df['pesosalida'] = pd.to_numeric(df['pesosalida'], errors='coerce')

        # Reglas de Negocio: Estado Operativo
        df['estado'] = df['pesosalida'].apply(
            lambda x: 'COMPLETADO' if pd.notnull(x) and x > 0 else 'EN PLANTA'
        )

        # Cálculo de Peso Neto Seguro
        df['peso_neto'] = df.apply(
            lambda r: abs(r['pesoentra'] - r['pesosalida']) if r['estado'] == 'COMPLETADO' else None,
            axis=1
        )

        # Limpiar textos nulos (NaN a cadena vacía) para mejor visualización
        cols_texto = ['producto', 'provclie', 'origen', 'destino', 'observacio']
        for c in cols_texto:
            df[c] = df[c].fillna('').astype(str).str.strip()

        return df

    except Exception as e:
        st.error(f"Error en consulta BD: {e}")
        return pd.DataFrame()