import os
import pandas as pd
from sqlalchemy import create_engine
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BD_PASSWORD = os.getenv("BD_PASSWORD")
CADENA_CONEXION = f"postgresql+psycopg2://postgres.kdhcozdgnmwstnnpvafy:{BD_PASSWORD}@aws-0-ca-central-1.pooler.supabase.com:6543/postgres?sslmode=require"


@st.cache_data(ttl=300)  # Guarda los datos en memoria por 5 minutos (300 segundos)
def cargar_datos_movimientos():
    """Lee la tabla de movimientos desde PostgreSQL en Supabase."""
    try:
        engine = create_engine(CADENA_CONEXION)
        query = "SELECT * FROM movimientos_bascula;"
        df = pd.read_sql(query, engine)
        
        # Limpieza básica de fechas y números
        if 'fechaentra' in df.columns:
            df['fechaentra'] = pd.to_datetime(df['fechaentra'], errors='coerce')
        if 'pesoentra' in df.columns:
            df['pesoentra'] = pd.to_numeric(df['pesoentra'], errors='coerce').fillna(0)
        if 'pesosalida' in df.columns:
            df['pesosalida'] = pd.to_numeric(df['pesosalida'], errors='coerce').fillna(0)
            
        return df
    except Exception as e:
        st.error(f"Error al cargar datos desde la base de datos: {e}")
        return pd.DataFrame()