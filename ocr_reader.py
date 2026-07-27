import pytesseract
import cv2
import numpy as np
from pdf2image import convert_from_path
from PIL import Image, ImageFilter

def procesar_img(img):

    # PIL -> OpenCV
    img = np.array(img)

    # gris
    gray = cv2.cvtColor(
        img,
        cv2.COLOR_RGB2GRAY
    )

    # =====================================================
    # BINARIZACIÓN
    # =====================================================

    thresh = cv2.threshold(
        gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )[1]

    # =====================================================
    # DESKEW (ENDEREZAR)
    # =====================================================

    coords = np.column_stack(
        np.where(thresh < 255)
    )

    angle = cv2.minAreaRect(
        coords
    )[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    
    (h, w) = thresh.shape[:2]

    center = (w // 2, h // 2)

    M = cv2.getRotationMatrix2D(
        center,
        angle,
        1.0
    )

    rotated = cv2.warpAffine(
        thresh,
        M,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    # =====================================================
    # REDUCCIÓN DE RUIDO
    # ===================================================== 

    rotated = cv2.medianBlur(
        rotated,
        3
    )

    #OpenCV -> PIL
    final = Image.fromarray(rotated)
    return final


def leer_imagen(ruta):

    texto = ""

    # =====================================================
    # PDF ESCANEADO
    # =====================================================

    if ruta.lower().endswith(".pdf"):
        paginas = convert_from_path(
            ruta,
            dpi=400
        )

        for pagina in paginas:

            # mejorar imagen
            pagina = procesar_img(pagina)

            texto += pytesseract.image_to_string(
                pagina,
                lang="spa",
                config="--oem 3 --psm 6"
            )

    # =====================================================
    # JPG / PNG
    # =====================================================
    
    else:

        img = Image.open(ruta)

        # mejorar imagen
        img = procesar_img(img)

        texto = pytesseract.image_to_string(
            img,
            lang="spa",
            config="--oem 3 --psm 4"
        )

    return texto
