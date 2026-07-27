import re


# =========================================================
# NORMALIZAR EMPRESA
# =========================================================

def normalizar_empresa(texto):

    if not texto:
        return ""
    
    texto = texto.upper()

    # quitar acentos
    reemplazos = {
        "Á": "A",
        "É": "E",
        "Í": "I",
        "Ó": "O",
        "Ú": "U",
        "Ñ": "N",
    }

    for a, b in reemplazos.items():
        texto = texto.replace(a, b)

     # eliminar simbolos
    texto = re.sub(r"[^\w\s]", " ", texto)

    # espacios multiples
    texto = re.sub(r"\s+", " ", texto)

    # =========================================================
    #   NORMALIZAR FORMA JURÍDICA
    # =========================================================

    texto = re.sub(
        r"\bSOCIEDAD\s+LIMITADA\b",
        "SL",
        texto
    )

    texto = re.sub(
        r"\bS[\s\.\-]*L[\s\.]*\b",
        "SL",
        texto
    )
    
   

    # espacios múltiples
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()

# =========================================================
# DATOS PROPIOS
# =========================================================

DATOS_PROPIOS_FUERTES = {
    " SL",
    "ESB00000000",
    "B00000000",
}

DATOS_PROPIOS_DEBILES = {
    "STREET",
}


def es_dato_propio(valor):

    if not valor:
        return False

    v = normalizar_empresa(valor)

    for d in DATOS_PROPIOS_FUERTES:

        d_norm = normalizar_empresa(d)

        if d_norm in v:
            return True

    return False


def score_dato_propio(valor):

    if not valor:
        return 0

    v = valor.upper()

    score = 0

    for d in DATOS_PROPIOS_DEBILES:

        if d in v:
            score -= 30

    return score


# =========================================================
# LIMPIEZA OCR
# =========================================================

def limpiar_texto(texto):

    texto = texto.replace("|", " ")
    texto = texto.replace("€", " EUR ")
    texto = texto.replace("_", " ")

    # OCR raros
    texto = texto.replace("", "-")
    texto = texto.replace("", ":")
    texto = texto.replace("–", "-")
    texto = texto.replace("—", "-")
    texto = texto.replace("−", "-")

    texto = texto.replace("\r", "\n")

    # mantener líneas
    texto = re.sub(r"[ \t]+", " ", texto)

    return texto.strip().upper()


# =========================================================
# VALIDACIÓN
# =========================================================

def es_factura_valida(valor):

    if not valor:
        return False

    valor = valor.strip().upper()

    basura = {
        "EUR",
        "IVA",
        "TOTAL",
        "COMISION",
        "PERIODO",
        "TRANSFERENCIAS",
        "DESGLOSE",
        "TARJETA",
        "FACTURA",
        "INVOICE",
        "BASE",
        "CUOTA",
        "CLIENTE",
        "FECHA",
        "OPERATIVO",
        "INVOICE-NUMBER",
        "FACTURA-POR-CUOTA",
    }

    if valor in basura:
        return False

    # VAT europeo
    if re.fullmatch(r"[A-Z]{2}\d{8,}", valor):
        return False

    # CIF español
    if re.fullmatch(r"ES[A-Z0-9]{8,}", valor):
        return False

    # DNI
    if re.fullmatch(r"\d{8}[A-Z]", valor):
        return False

    return True


# =========================================================
# IMPORTES
# =========================================================

def normalizar_importe(valor):

    if not valor:
        return None

    valor = valor.strip().replace(" ","")

    # formato europeo
    # 1.234,56

    if "." in valor and "," in valor:
        if valor.rfind(",") > valor.rfind("."):
            valor = valor.replace(".", "")
            valor = valor.replace(",", ".")
    
    # 24,00

    elif "," in valor:
        valor = valor.replace(",", ".")
    
    # 24.00 no tocar
                
    try:

        n = float(valor)

        if 0 < n < 1_000_000:
            return round(n, 2)     
        
    except:
        pass

    return None


# =========================================================
# NORMALIZAR FECHA
# =========================================================
def normalizar_fecha(fecha):
    fecha = fecha.replace("-", "/")
    partes = fecha.split("/")

    if len (partes) !=3:
        return fecha
    #año corto
    if len(partes[2]) == 2:
        anio = int(partes[2])
        if anio <= 50:
            partes[2] = f"20{anio:02d}"
        else:
            partes[2] = f"19{anio:02d}"
    return "/".join(partes)

# =========================================================
# FECHA
# =========================================================

def extraer_fecha(texto):

    patrones = [

        # 02/01/2026
        r"\b\d{2}[/-]\d{2}[/-]\d{4}\b",

        # 02/01/26
        r"\b\d{2}[/-]\d{2}[/-]\d{2}\b",
    ]

    fechas = []

    for p in patrones:

        fechas.extend(
            re.findall(p, texto)
        )

    if not fechas:
        return ""

    fecha = fechas[0]

    fecha = fecha.replace("-", "/")

    partes = fecha.split("/")

    # año corto -> largo
    if len(partes[2]) == 2:

        anio = int(partes[2])

        if anio <= 50:
            partes[2] = f"20{anio:02d}"
        else:
            partes[2] = f"19{anio:02d}"

        fecha = "/".join(partes)

    return fecha

# =========================================================
# FECHA VENCIMIENTO / PAGO
# =========================================================

def extraer_fecha_vencimiento(texto, fecha_factura=""):

    if not texto:
        return fecha_factura
    
    lineas = texto.upper().splitlines()

    labels = [
        "TO BE PAID UNTIL",
        "VTO. CUOTA FACTURADA",
        "VTO CUOTA FACTURADA",
        "FECHA VENCIMIENTO",
        "FECHAS DE VENCIMIENTO",
        "FECHA DE VENCIMIENTO",
        "FECHA DE CARGO",
        "VENCIMIENTO",
    ]
    patron_fecha = r"\b\d{2}[/-]\d{2}[/-]\d{2,4}\b"

    for i, linea in enumerate(lineas):
        try:
            l = linea.strip()
            # =========================================================
            # BUSCAR LABEL
            # =========================================================
            if not any(label in l for label in labels):
                continue       
            # =========================================================
            # 1) BUSCAR EN LA MISMA LINEA
            # ========================================================= 
            m = re.search(
                patron_fecha,
                l
            )  

            if m:
                fecha = m.group(0)
                return normalizar_fecha(fecha)
            
            # =========================================================
            # 2) BUSCAR EN LA LINEA SIGUIENTE
            # ========================================================= 
            if i + 1 < len(lineas):
                siguiente = lineas[i+1].strip()

                m = re.search(
                    patron_fecha,
                    siguiente
                )

                if m:
                    fecha = m.group(0)
                    return normalizar_fecha(fecha)
            
        except:
            continue

   
    # fallback = fecha factura
    return fecha_factura

# =========================================================
# NUMERO FACTURA
# =========================================================

def extraer_num_factura(texto):

    lineas = texto.splitlines()

    patrones = [

        r"INVOICE\s*NUMBER\s*[:\-]?\s*(.+)",
        r"INVOICE\-NUMBER\s*[:\-]?\s*(.+)",
        r"INVOICE\s*NO\.?\s*[:\-]?\s*(.+)",

        r"FACTURA\s*(?:Nº|N°|NO|NUMERO|NUM|N\.º)?\.?\s*[:\-]?\s*(.+)",

        r"RECIBO\s*[:\-]?\s*(.+)",
    ]

    basura = {
        "INVOICE",
        "NUMBER",
        "FACTURA",
        "CUOTA",
        "FACTURA-POR-CUOTA",
        "INVOICE-NUMBER",
        "QR TRIBUTARIO",
    }

    for linea in lineas:

        linea = linea.strip().upper()

        # ignorar líneas vacias
        if not linea:
            continue
        
        for p in patrones:

            m = re.search(
                p,
                linea,
                re.IGNORECASE
            )

            if not m:
                continue

            resto = m.group(1).strip()

            # cortar en "refer" si aparece
            if "REFER" in resto.upper():
                resto = resto.split("REFER")[0].strip()


            # =====================================================
            # PRIORIDAD ABSOLUTA:
            # FACTURA Nº 1260002860
            # =====================================================

            m_num = re.match(
                r"^\s*(\d{6,})\b",
                resto
            )

            if m_num:
                return m_num.group(1)

            # =========================================================
            # CANDIDATOS
            # =========================================================
            candidatos = []

            # =========================================================
            # FORMATO MIXTO: 
            # =========================================================

            candidatos.extend(
                re.findall(
                r"\b[A-Z0-9]+(?:[-\/\. ][A-Z0-9]+)+\b",
                resto
                )
            )

            # =========================================================
            # SOLO NUMEROS LARGOS
            # =========================================================
            candidatos.extend(
                re.findall(
                    r"\b\d{6,}\b",
                    resto
                )
            )

            # =========================================================
            # FX 4444
            # =========================================================

            m_ft = re.search(
                r"\bFT\s*\d{3,}\b",
                resto
            )

            if m_ft:
                return m_ft.group(0).replace(" ", " ")

            # =========================================================
            # ALFANUMERICOS PEGADOS
            # =========================================================

            candidatos.extend(
                 re.findall(
                    r"\b[A-Z0-9]*[A-Z][A-Z0-9]*\d[A-Z0-9]*\b",
                    resto
                )
            )
            # VALIDAR

            for valor in candidatos:

                valor = valor.strip(" .:_/")

                valor_limpio = (
                    valor.replace("-", "")
                         .replace("/", "") 
                         .replace(" ", "") 
                ) 
                # mínimo real
                if len(valor_limpio) < 4:
                    continue
                # evitar basura exacta
                if valor in basura:
                    continue
                # evitar frases basura
                if any(x in valor for x in basura):
                    continue
                # evitar fechas
                if re.fullmatch(
                    r"\d{2}[/-]\d{2}[/-]\d{2,4}",
                    valor
                ):
                    continue
                # evitar meses
                if any(mes in valor for mes in[
                    "ENE", "FEB", "MAR", "ABR",
                    "MAY", "JUN", "JUL", "AGO",
                    "SEP", "OCT", "NOV", "DIC"
                ]):
                    continue
                # evitar VAT europeo IE9813461A
                if re.fullmatch(
                    r"[A-Z]{2}\d{7,}[A-Z0-9]?",
                    valor
                ):
                    continue
                # evitar CIF español ESB22390090
                if re.fullmatch(
                    r"ES[A-Z0-9]{8,}",
                    valor
                ):
                    continue
                # evitar años sueltos
                if re.fullmatch(
                    r"20\d{2}",
                    valor
                ):
                    continue
                # evitar textos tipo:
                # 2026 EV 1 QR TRIBUTARIO
                if len(valor.split()) > 3:
                    continue
                # evitar frase
                if "QUE LIQUIDA" in valor:
                    continue
                # evitar importes tipo 50 EUR
                if re.fullmatch(
                    r"\d+(?:[.,]\d+)?\s?(EUR|USD|ARS)",
                    valor
                ):
                    continue
                """
             
                # evitar importes
                if re.fullmatch(r"\d+(?:[.,]\d+)?", valor):
                    continue   
                """
                # evitar monedas
                if any(moneda in str(valor) for moneda in [
                    "EUR",
                    "USD",
                    "ARS",
                ]):
                    continue
            
                return valor
    
    return "SIN-NUMERO"

# =========================================================
# NIF / VAT
# =========================================================

def extraer_nif(texto):

    lineas = texto.splitlines()

    candidatos = []

    for linea in lineas:

        l = linea.upper()

        # =================================================
        # SOLO LINEAS FISCALES
        # =================================================

        if not any(x in l for x in [
            "VAT",
            "NIF",
            "CIF",
            "CUIT",
            "VAT NUMBER",
            "NIF/CIF",
            "CIF/NIF",
        ]):
            continue

        # =================================================
        # VAT EUROPEO
        # =================================================

        vats = re.findall(
            r"\b[A-Z]{2}[A-Z0-9]{8,14}\b",
            l
        )

        for v in vats:

            # ignorar VAT propio
            if es_dato_propio(v):
                continue

            score = 100

            if "VAT" in l:
                score += 40

            candidatos.append((score, v))

        # =================================================
        # CIF ESPAÑOL
        # =================================================

        cifs = re.findall(
            r"\b[A-Z][\- ]?\d{8}\b",
            l
        )

        for c in cifs:

            c = c.replace("-", "").replace(" ", "")

            # ignorar CIF propio
            if es_dato_propio(c):
                continue

            score = 90

            if "CIF" in l:
                score += 30

            candidatos.append((score, c))



        # =================================================
        # CUIT ARGENTINO
        # =================================================

        cuits = re.findall(
            r"\b\d{2}[- ]?\d{8}[- ]?\d\b",
            l
        )

        for c in cuits:

            c = c.replace("-", "").replace(" ", "")

            score = 85

            if "CUIT" in l:
                score += 30 
            
            candidatos.append((score, c))

        # =================================================
        # DNI
        # =================================================

        dnis = re.findall(
            r"\b\d{8}[A-Z]\b",
            l
        )

        for d in dnis:

            if es_dato_propio(d):
                continue

            candidatos.append((20, d))

    if candidatos:

        candidatos.sort(reverse=True)

        return candidatos[0][1]

    return ""

# =========================================================
# PAIS
# =========================================================

def inferir_pais(nif):

    if not nif:
        return ""

    nif = nif.upper().strip()

    # =====================================================
    # VAT EUROPEO
    # =====================================================

    if nif.startswith("IE"):
        return "Irlanda"

    if nif.startswith("FR"):
        return "Francia"

    if nif.startswith("DE"):
        return "Alemania"

    if nif.startswith("IT"):
        return "Italia"

    if nif.startswith("PT"):
        return "Portugal"

    if nif.startswith("ES"):
        return "España"

    if nif.startswith("LV"):
        return "Letonia"
    
    # =====================================================
    # CIF ESPAÑOL
    # =====================================================

    if re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{8}", nif):
        return "España"
    
    # =====================================================
    # CUIT ARGENTINO
    # =====================================================

    if re.fullmatch(r"\d{11}", nif) and nif.startswith(("20","23","24","27","30","33","34")):
        return "Argentina"
    
    # =====================================================
    # DNI ESPAÑOL
    # =====================================================

    if re.fullmatch(r"\d{8}[A-Z]", nif):
        return "España"

    return "Revisar"

# =========================================================
# IVA
# =========================================================

def extraer_iva(texto):

    if not texto:
        return 0
    
    lineas = texto.upper().splitlines()

    IVAS_VALIDOS = {0, 4, 10, 21}

    candidatos = []

    # =========================================================
    # PATRONES IVA
    # =========================================================
    patrones = [
        # IVA 21%
        r"(\d{1,2})\s?%",
        # OCR sin %   IVA 21
        r"\b(?:4|10|21)\b",
    ]

    # =========================================================
    # PRIORIDAD:
    # Líneas fiscales
    # =========================================================

    palabras_iva = [
        "IVA",
        "VAT",
        "TAX",
        "IMPUESTO",
    ]
    for linea in lineas:
        l = linea.upper()

        # solo líneas relacionadas con IVA
        if not any(p in l for p in palabras_iva):
            continue

        # =========================================================
        # BUSCAR PATRONES
        # =========================================================
        for patron in patrones:
            encontrados = re.findall(patron, l)

            for e in encontrados:
                try:
                    iva = int(e)
                    # solo IVAs válidos España
                    if iva not in IVAS_VALIDOS:
                        continue

                    score = 100

                    # prioridad extra
                    if "IVA" in l:

                        score += 50

                    if "VAT" in l:
                        score += 30
                                             

                    candidatos.append((score, iva))
                except:
                    pass
        
    # =========================================================
    # SI ENCONTRO IVA BUENO --> usar
    # =========================================================
    if candidatos:
        candidatos.sort(reverse=True)

        return candidatos[0][1]  
    
    # =========================================================
    # FALLBACK GLOBAL
    # =========================================================
    for patron in patrones:
        encontrados = re.findall(
        patron,
        texto.upper()
        )
        for e in encontrados:
            try:
                iva = int(e)

                if iva  in IVAS_VALIDOS:
                    return iva
            
            except:
                pass

    return 0
    

# =========================================================
# IMPORTES
# =========================================================

def extraer_importes(texto):

    lineas = texto.splitlines()
    candidatos_total = []

    patrones_importe = [

        # €24.00  o -€24.00
        r"€\s*(-?\d+(?:[.,]\d{2,4})?)",

        # 24.00 € o -24.00 €
        r"(-?\d+(?:[.,]\d{2,4})?)\s*€",

        # EUR 24.00 o EUR -24.00
        r"EUR\s*(-?\d+(?:[.,]\d{2,4})?)",

        # 24.00 EUR o -24.00 EUR
        r"(-?\d+(?:[.,]\d{2,4})?)\s*EUR",
    ]

    texto_unido = texto.replace("\n", "")

    # =========================================================
    # BUSCAR TOTALES PRIORITARIOS
    # =========================================================

    hay_total_factura = False

    candidatos_total = []

    for linea in lineas:
        l = linea.upper()

        score = 0

        # =========================================================
        # PRIORIDAD ALTA
        # TOTAL FACTURA
        # =========================================================

        if "TOTAL FACTURA" in l:
            score = 300
            hay_total_factura = True
        elif "TOTAL EUR"  in l:
            score = 280 
        elif "ORDER TOTAL" in l:
            score = 250
        elif "TOTAL A PAGAR" in l:
            score = 200
        
        
        elif (
            "TOTAL" in l
            and "FUERA" not in l
            and "EXENTO" not in l
            and "NO SUJETO" not in l
        ):
            score = 100
        else: continue
        
        # =========================================================
        # EXTRAER IMPORTES
        # =========================================================

        for patron in patrones_importe:

            encontrados = re.findall(
                patron,
                linea,
                re.IGNORECASE
            )

            for e in encontrados:
                v = normalizar_importe(e)

                if v is not None:
                    candidatos_total.append(
                        (score, v)
                    )
    
    # =========================================================
    # SI HAY TOTAL EXPLICITO -> USARLO
    # =========================================================

    if candidatos_total:
        candidatos_total.sort(
            key=lambda x: (x[0], x[1]),
            reverse=True
        )
        total = candidatos_total[0][1]

    else:

        # fallback
        valores = []

        for patron in patrones_importe:
            encontrados = re.findall(
                patron,
                texto,
                re.IGNORECASE
            )

            for e in encontrados:
                v = normalizar_importe(e)

                if v is not None:
                    valores.append(v)

        if not valores:
            return {
                "base" : 0,
                "total" : 0,
                "fuera_base" : 0,
                "total_sujeto" : 0,
            }
        
        m = re.search(
            r"TOTAL\s*\$?\s*(-?\d+(?:[.,]\d{2,4})?)",
            texto_unido,
            re.IGNORECASE
        )
        if m:
            total = normalizar_importe(m.group(1))
        else:
            total = max(valores)

    # =========================================================
    # CONCEPTOS FUERA DE BASE IMPONIBLE
    # =========================================================
    fuera_base = 0

    valores_detectados = set()
    for linea in lineas:
        l = linea.upper()

        if any(x in l for x in [
            "CONCEPTOS FUERA",
            "CONCEPTOS FUERA BASE IMPONIBLE",
          
        ]):
            for patron in patrones_importe:

                encontrados = re.findall(
                    patron,
                    linea,
                    re.IGNORECASE
                )

                for e in encontrados:
                    v = normalizar_importe(e)

                    if (
                        v is not None
                        and v not in valores_detectados
                    ):
                        valores_detectados.add(v)
                        fuera_base += v

    # =========================================================
    # IVA
    # =========================================================
    
    iva = extraer_iva(texto)

    # =========================================================
    # TOTAL SUJETO A IVA
    # =========================================================
    
    if hay_total_factura:
        # TOTAL FACTURA ya excluye fuera_base
        total_con_iva = total

    else:
        # TOTAL A PAGAR incluye fuera_base
        total_con_iva = total - fuera_base

        if total_con_iva <= 0:
            total_con_iva = total
    
    # =========================================================
    # BASE IMPONIBLE
    # =========================================================

    if iva > 0:

        base = round(
            total_con_iva / (1 + iva / 100),
            2
        )

    else:

        base = total_con_iva

    return {
        "base": round(base, 2),
        "total": round(total, 2),
        "fuera_base": round(fuera_base, 2),
        "total_sujeto": round(total_con_iva, 2),
    }

# =========================================================
# PROVEEDOR
# =========================================================

def extraer_proveedor(texto):

    lineas = [
        l.strip()
        for l in texto.splitlines()
        if l.strip()
    ]

    proveedores_conocidos = {
        " S.L.": " S.L.",
    }

    texto_upper = texto.upper()

    # =====================================================
    # PRIORIDAD ABSOLUTA
    # =====================================================

    for k, v in proveedores_conocidos.items():

        if k in texto_upper:
            return v

    candidatos = []

    basura = [
        "INVOICE",
        "FACTURA",
        "BILLED TO",
        "DESCRIPTION",
        "PRICE",
        "TOTAL",
        "VAT",
        "ORDER TOTAL",
        "QUESTION",
        "CONCERNS",
        "CONTACT",
        "THANKS AGAIN",
        "SUBSCRIPTION",
        "TRANSACCIONES",
        "TRANSFERIDO",
        "TRANSFERENCIA",
        "VENCIMIENTO",
        "TRATAMIENTO",
        "GUATIZALEMA",
    ]

    paises = [
        "SPAIN",
        "ESPAÑA",
        "LATVIA",
        "IRELAND",
    ]

    ciudades = [
        "HUESCA",
        "MONZON",
        "BARCELONA",
        "RIGA",
    ]

    for linea in lineas:

        l = linea.upper().strip()

        # =================================================
        # IGNORAR DATOS PROPIOS
        # =================================================

        if es_dato_propio(l):
            continue

        # =================================================
        # IGNORAR BASURA
        # =================================================

        if any(x in l for x in basura):
            continue

        if any(x == l for x in paises):
            continue

        if any(x in l for x in ciudades):
            continue

        # líneas con CP
        if re.search(r"\b\d{5}\b", l):
            continue

        # direcciones
        if any(x in l for x in [
            "CALLE",
            "STREET",
            "AVENIDA",
            "ROAD",
            "ADDRESS",
        ]):
            continue

        # emails/webs
        if "@" in l or "WWW." in l:
            continue

        # líneas técnicas
        if any(x in l for x in [
            "TRANSACTION",
            "APPROVAL",
            "ACCOUNT",
            "BANK",
            "SORT CODE",
            "EUR",
            "IVA",
            "BALANCE",
        ]):
            continue

        # demasiado numérico
        if re.search(r"\d{4,}", l):
            continue

        # =================================================
        # MATCH EMPRESA / PERSONA
        # =================================================

        if re.fullmatch(r"[A-ZÁÉÍÓÚÑ0-9\"'&,.\- ]{5,}", l):

            palabras = l.split()

            if len(palabras) < 2:
                continue

            score = 0

            # empresas típicas
            if any(x in l for x in [
                "SL",
            ]):
                score += 80

            # nombres persona
            if "," in l:
                score += 60

            # líneas cortas mejor
            if len(l) < 40:
                score += 20

            # penalizar si parece dirección
            if re.search(r"\d", l):
                score -= 40

            candidatos.append((score, l.title()))

    if candidatos:

        candidatos.sort(reverse=True)

        return candidatos[0][1]

    return ""

# =========================================================
# CONCEPTO
# =========================================================

REGLAS_CONCEPTO = {

    "Combustible": [
        "gasoleo",
        "diesel",
        "gasolina",
        "combustible"
    ],

    "Suministros": [
        "movistar",
        "electricidad",
        "agua"
    ],

    "Arrendamiento": [
        "arrendamiento",
        "leasing",
        "cuota"
    ],

    "Comisiones": [
        "sumup",
        "comision"
    ],

    "Mercancía": [
        "abono mercancia",
        "bebidas"
    ],

    "Transporte": [
        "transporte",
        "portes"
    ],

    "Seguridad": [
        "vigilancia"
    ],

    "Limpieza": [
        "limpieza"
    ],

    "Tasas": [
        "punto verde"
    ],

    "Gestión": [
        "nota simple"
    ],

}


def inferir_concepto(descripcion):

    if not descripcion:
        return "Varios"

    d = descripcion.lower()

    d = d.replace("á", "a") \
         .replace("é", "e") \
         .replace("í", "i") \
         .replace("ó", "o") \
         .replace("ú", "u")

    for concepto, palabras in REGLAS_CONCEPTO.items():

        for p in palabras:

            if p in d:
                return concepto

    return "Varios"


# =========================================================
# VALIDACION FINAL
# =========================================================

def factura_valida(numero, total):

    return bool(
        numero and
        numero != "SIN-NUMERO" and
        total > 0
    )


# =========================================================
# PRINCIPAL
# =========================================================

def extraer_campos(texto):

    texto = limpiar_texto(texto)

    numero = extraer_num_factura(texto)

    fecha = extraer_fecha(texto)

    fecha_vencimiento = extraer_fecha_vencimiento(texto, fecha)

    nif = extraer_nif(texto)

    pais = inferir_pais(nif)

    proveedor = extraer_proveedor(texto)

    iva = extraer_iva(texto)

    importes = extraer_importes(texto)

    base = importes["base"]

    total = importes["total"]

    fuera_base = importes["fuera_base"]

    total_sujeto = importes["total_sujeto"]


    concepto = inferir_concepto(texto)

    print("NUMERO:", numero)
    print("TOTAL:", total)
    print("NIF:", nif)

    if not factura_valida(numero, total):
        return []

    lineas = []

    linea_principal = {

        "Num factura": numero,

        "Fecha": fecha,

        "Fecha de vencimiento": fecha_vencimiento,

        "Descripción": texto[:120],

        "Nombre del contacto": proveedor,

        "NIF": nif,

        "País": pais,

        "Concepto": concepto,

        "Descripción del producto": "",

        "Precio unidad": total_sujeto,

        "Base imponible": base,

        "IVA %": iva,

        "Cantidad cobrada": total,

        "Fecha de cobro": fecha,

        "Unidades": 1,

        "Descuento %": 0,

        "Retención %": 0,

        "Inv. Suj. Pasivo (1/0)": 0,

        "Operación": "general",

        "Moneda": "eur",

        "Cambio de moneda": 1,
    }

    lineas.append(linea_principal)

    if fuera_base > 0:
        linea_fuera = {
            "Num factura": numero,

            "Fecha": fecha,

            "Fecha de vencimiento": fecha_vencimiento,

            "Descripción": "CONCEPTOS FUERA BASE IMPONIBLE",

            "Nombre del contacto": proveedor,

            "NIF": nif,

            "País": pais,

            "Concepto": "Otros",

            "Descripción del producto": "",

            "Precio unidad": fuera_base,

            "Base imponible": fuera_base,

            "IVA %": 0,

            "Cantidad cobrada": fuera_base,

            "Fecha de cobro": fecha,

            "Unidades": 1,

            "Descuento %": 0,

            "Retención %": 0,

            "Inv. Suj. Pasivo (1/0)": 0,

            "Operación": "general",

            "Moneda": "eur",

            "Cambio de moneda": 1,

        }
        lineas.append(linea_fuera)

    return lineas


# =========================================================
# PARSER BASE
# =========================================================

def parser_base(texto):

    texto = limpiar_texto(texto)

    importes = extraer_importes(texto)

    return {

        "numero": extraer_num_factura(texto),

        "fecha": extraer_fecha(texto),

        "nif": extraer_nif(texto),

        "importe_base": importes["base"],

        "importe_total": importes["total"],

        "importe_fuera_base": importes["fuera_base"],

        "importe_sujeto": importes["total_sujeto"],

        "iva": extraer_iva(texto),

        "raw_text": texto,
    }