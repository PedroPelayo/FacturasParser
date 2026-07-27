import pdfplumber

def leer_pdf(archivo):
    texto=""

    with pdfplumber.open(archivo) as pdf:
        for pagina in pdf.pages:
            texto+=pagina.extract_text() + "\n"

    return texto