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
    try:
        engine = create_engine(CADENA_CONEXION)
        query = "SELECT DISTINCT placavehi FROM movimientos_bascula WHERE placavehi IS NOT NULL ORDER BY placavehi;"
        df = pd.read_sql(text(query), engine)
        return df['placavehi'].dropna().tolist()
    except Exception:
        return []

@st.cache_data(ttl=300)
def cargar_datos_movimientos(fecha_inicio, fecha_fin):
    """
    Descarga movimientos cruzando con los catálogos para obtener nombres reales.
    """
    try:
        engine = create_engine(CADENA_CONEXION)
        
        # Consulta SQL con JOINs y COALESCE (Si no hay nombre, muestra el ID)
        query = """
            SELECT 
                m.tiquete, 
                m.fechaentra, 
                m.horaentra, 
                m.fechasali, 
                m.horasalida,
                m.placavehi, 
                m.origen, 
                m.destino, 
                m.observacio,
                m.pesoentra, 
                m.pesosalida,
                COALESCE(p.nombre, m.producto) AS producto,
                COALESCE(c.nombre, m.provclie) AS provclie,
                COALESCE(cond.nombre, m.conductor) AS conductor
            FROM movimientos_bascula m
            LEFT JOIN cat_productos p ON m.producto = p.producto
            LEFT JOIN cat_provclie c ON m.provclie = c.provclie
            LEFT JOIN cat_conductor cond ON m.conductor = cond.cedula
            WHERE m.fechaentra BETWEEN :f_inicio AND :f_fin
            ORDER BY m.fechaentra DESC, m.horaentra DESC;
        """
        
        df = pd.read_sql(text(query), engine, params={"f_inicio": fecha_inicio, "f_fin": fecha_fin})

        if df.empty:
            return pd.DataFrame()

        # Limpieza de Fechas
        df['fechaentra'] = pd.to_datetime(df['fechaentra']).dt.strftime('%Y-%m-%d')
        df['fechasali'] = pd.to_datetime(df['fechasali']).dt.strftime('%Y-%m-%d')
        
        # Numéricos
        df['pesoentra'] = pd.to_numeric(df['pesoentra'], errors='coerce')
        df['pesosalida'] = pd.to_numeric(df['pesosalida'], errors='coerce')

        # Estado y Peso Neto
        df['estado'] = df['pesosalida'].apply(
            lambda x: 'COMPLETADO' if pd.notnull(x) and x > 0 else 'EN PLANTA'
        )
        df['peso_neto'] = df.apply(
            lambda r: abs(r['pesoentra'] - r['pesosalida']) if r['estado'] == 'COMPLETADO' else None,
            axis=1
        )

        # Limpiar textos nulos
        cols_texto = ['producto', 'provclie', 'conductor', 'origen', 'destino', 'observacio']
        for c in cols_texto:
            df[c] = df[c].fillna('').astype(str).str.strip()

        return df

    except Exception as e:
        st.error(f"Error en consulta BD: {e}")
        return pd.DataFrame()