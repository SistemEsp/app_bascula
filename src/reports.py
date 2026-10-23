from fpdf import FPDF
import pandas as pd
from datetime import datetime

class PDFReporte(FPDF):
    def header(self):
        # Membrete Empresarial
        self.set_font("helvetica", "B", 14)
        self.cell(0, 8, "CONTROL DE BÁSCULA - RELLENO SANITARIO", border=0, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("helvetica", "", 10)
        self.cell(0, 6, "Reporte Oficial de Pesajes Vehiculares", border=0, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(5)

    def footer(self):
        # Paginación
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.cell(0, 10, f"Página {self.page_no()} | Generado el: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C")

def generar_pdf_pesajes(df, titulo_filtros="Filtros: Todos"):
    """
    Genera un archivo PDF tabular a partir del DataFrame filtrado.
    """
    pdf = PDFReporte(orientation="landscape", unit="mm", format="A4")
    pdf.add_page()
    
    # Imprimir resumen de filtros aplicados
    pdf.set_font("helvetica", "I", 9)
    pdf.multi_cell(0, 6, txt=titulo_filtros, border=0)
    pdf.ln(3)

    # Configuración de la tabla
    columnas_pdf = [
        ("Tiquete", 20),
        ("Fecha", 22),
        ("Placa", 18),
        ("Organización / Cliente", 70),
        ("Producto", 55),
        ("Estado", 25),
        ("Peso Neto", 25)
    ]
    
    # Encabezado de la tabla
    pdf.set_font("helvetica", "B", 9)
    pdf.set_fill_color(200, 220, 255)
    for nombre, ancho in columnas_pdf:
        pdf.cell(ancho, 8, nombre, border=1, fill=True, align="C")
    pdf.ln()

    # Contenido de la tabla
    pdf.set_font("helvetica", "", 8)
    
    total_kg = 0
    
    for _, fila in df.iterrows():
        # Limitar textos largos para no desbordar celdas
        tiquete = str(fila.get('Tiquete', ''))[:10]
        fecha = str(fila.get('Fecha Ingreso', ''))[:10]
        placa = str(fila.get('Placa', ''))[:8]
        cliente = str(fila.get('Organización / Cliente', ''))[:35]
        producto = str(fila.get('Producto / Material', ''))[:30]
        estado = str(fila.get('Estado', ''))
        peso_neto_str = str(fila.get('Peso Neto', 'PENDIENTE'))
        
        # Calcular totales (Sumamos solo si es un número válido y está COMPLETADO)
        if estado == "COMPLETADO" and pd.notnull(fila.get('Peso Neto (Num)')):
            total_kg += fila['Peso Neto (Num)']

        pdf.cell(columnas_pdf[0][1], 6, tiquete, border=1, align="C")
        pdf.cell(columnas_pdf[1][1], 6, fecha, border=1, align="C")
        pdf.cell(columnas_pdf[2][1], 6, placa, border=1, align="C")
        pdf.cell(columnas_pdf[3][1], 6, cliente, border=1)
        pdf.cell(columnas_pdf[4][1], 6, producto, border=1)
        pdf.cell(columnas_pdf[5][1], 6, estado, border=1, align="C")
        pdf.cell(columnas_pdf[6][1], 6, peso_neto_str, border=1, align="R")
        pdf.ln()

    # Fila de Totales
    pdf.set_font("helvetica", "B", 10)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(210, 8, "TOTAL TONELADAS NETAS (COMPLETADAS):", border=1, align="R", fill=True)
    pdf.cell(25, 8, f"{total_kg / 1000:,.2f} TN", border=1, align="R", fill=True)
    
    # Generar array de bytes para la descarga web
    return bytes(pdf.output())