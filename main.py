import os
import pandas as pd
import traceback

from pdf_reader import leer_pdf
from ocr_reader import leer_imagen
from parser_fields import extraer_campos

# -------- VALIDADOR DE FILAS --------
def fila_valida(row):

    basura = {
        "", ".", ".:", "PAGADO", "nº", "núm:", "ción"
    }

    num_factura = str(row.get("Num factura", "")).strip()

    # solo eliminar basura obvia
    if num_factura in basura:
        return False

    return True


# -------- PROCESAMIENTO --------

facturas_dir="input_facturas"

resultados=[]

facturas_ok = 0

# crea carpeta output si no existe
os.makedirs(
    "output",
    exist_ok=True
)

for archivo in sorted(os.listdir(facturas_dir)):

    print(f"\nProcesando {archivo}...")

    ruta=os.path.join(facturas_dir, archivo)

    try:

        if archivo.lower().endswith(".pdf"):
            texto=leer_pdf(ruta)
            # fallback OCR
            if not texto or len(texto.strip()) < 20:
                print("PDF escaneado -> usando OCR")
                texto = leer_imagen(ruta)
                
        elif archivo.lower().endswith((".jpg",".jpeg",".png")):
            texto=leer_imagen(ruta)

        else:
            continue

        # OCR vacio
        if not texto or len(texto.strip()) < 20:
            print(f"texto vacio: {archivo}")
            continue

        print(texto[:1000])

        # extraer datos

        datos = extraer_campos(texto)

        # agregar resultados

        if datos:
            resultados.extend(datos)
            facturas_ok += 1
        else:
            print(
                f"factura vacia o inválida: {archivo}"
            )

    except Exception as e:
        print("\n================================")
        print(f"ERROR PROCESANDO: {archivo}")
        print("================================")

        traceback.print_exc()

        print("================================\n")
  

# --------- EXPORTAR A EXCEL --------
if resultados:
    df=pd.DataFrame(resultados)

    # eliminar filas basura
    df = df[df.apply(fila_valida, axis=1)]

    output_excel = (
        "output/holded_import.xlsx"
    )

    df.to_excel(
        output_excel,
        index=False
    )

    print("\n================================")
    print(f"{facturas_ok} facturas procesadas.")

    print(f"{len(df)} líneas exportadas.")

    print(f"Excel generado: {output_excel}")

    print("Archivo Holded generado.")

    print("\n================================")

else:
    print(
        "No se encontraron datos válidos."
    )