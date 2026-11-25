
import hashlib
import unicodedata
import math

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


# Equivalencias entre las categorías de ambas tiendas.
# Ampliaremos este diccionario según los datos recolectados.

CATEGORIAS = {
    "graphics card": "Tarjetas gráficas",
    "graphics cards": "Tarjetas gráficas",
    "tarjeta grafica": "Tarjetas gráficas",
    "tarjetas graficas": "Tarjetas gráficas",

    "processor": "Procesadores",
    "processors": "Procesadores",
    "procesador": "Procesadores",
    "procesadores": "Procesadores",

    "motherboard": "Placas base",
    "motherboards": "Placas base",
    "placa base": "Placas base",
    "placas base": "Placas base",

    "memory": "Memoria RAM",
    "ram": "Memoria RAM",
    "memoria ram": "Memoria RAM",
    "memorias ram": "Memoria RAM",

    "hard drive & ssd": "Almacenamiento",
    "hard drive": "Almacenamiento",
    "discos duros": "Almacenamiento",
    "ssd": "Almacenamiento",
    "almacenamiento": "Almacenamiento",

    "pc power supply": "Fuentes de alimentación",
    "power supply": "Fuentes de alimentación",
    "fuentes de alimentacion": "Fuentes de alimentación",
    "fuente alimentacion pc": "Fuentes de alimentación",

    "case": "Cajas de PC",
    "cajas de pc": "Cajas de PC",
    "torres": "Cajas de PC",
    "cajas y torres": "Cajas de PC",

    "pc cooling": "Refrigeración",
    "refrigeracion": "Refrigeración",
    "refrigeracion y ventilacion": "Refrigeración",

    # Memoria RAM
    "pc ram": "Memoria RAM",

    # Almacenamiento
    "internal hard drive": "Almacenamiento",
    "external hard drive": "Almacenamiento",
    "hard drive ssd": "Almacenamiento",

    # Cajas de PC
    "pc cases": "Cajas de PC",
    "pc case": "Cajas de PC",

    # Refrigeración
    "cpu fan": "Refrigeración",
    "case fan": "Refrigeración",
    "water cooling": "Refrigeración",
    "pc thermal paste": "Refrigeración",
    }


def normalizar_texto(texto):
    """Elimina acentos y normaliza mayúsculas y espacios."""

    texto = unicodedata.normalize("NFKD", texto or "")

    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )

    return " ".join(texto.lower().split())


def normalizar_categoria(categorias):
    """Busca una equivalencia en las categorías de la tienda."""

    for categoria in reversed(categorias or []):

        clave = normalizar_texto(categoria)

        if clave in CATEGORIAS:
            return CATEGORIAS[clave]

    return "Sin clasificar"


class RecolectorPipeline:

    def __init__(self):
        self.vistos = set()

    def process_item(self, item, spider=None):

        a = ItemAdapter(item)

        # 1. Limpiar campos de texto

        for campo in ("titulo", "texto", "marca"):

            a[campo] = " ".join(
                (a.get(campo) or "").split()
            )

        # 2. Validar campos obligatorios

        if not a["titulo"] or not a.get("url"):
            raise DropItem("Falta titulo o URL")

        if a.get("precio") is None:
            raise DropItem("Falta precio: " + a["url"])

        # 3. Validar precio

        try:
            a["precio"] = float(a["precio"])

        except (ValueError, TypeError):
            raise DropItem("Precio inválido: " + a["url"])

        if not math.isfinite(a["precio"]) or a["precio"] <= 0:
            raise DropItem("Precio inválido: " + a["url"])

        # 4. Normalizar marca

        a["marca"] = a["marca"].upper()

        # 5. Normalizar moneda

        a["moneda"] = (a.get("moneda") or "EUR").upper()

        # 6. Limpiar categorías originales

        categorias = []

        for categoria in a.get("categorias") or []:

            if not isinstance(categoria, str):
                continue

            categoria = " ".join(categoria.split())

            if categoria and categoria not in categorias:
                categorias.append(categoria)

        a["categorias"] = categorias

        # 7. Asignar categoría común

        a["categoria"] = normalizar_categoria(categorias)

        # 8. Inicializar campos opcionales

        for campo in (
            "imagen",
            "disponibilidad",
            "valoracion",
            "num_opiniones",
            "ean",
            "mpn",
            "vendedor"
        ):

            if campo not in a:
                a[campo] = None

        # Normalizar valoración
        
        try:
            valoracion = float(a.get("valoracion"))

            a["valoracion"] = (
                valoracion
                if math.isfinite(valoracion) and 0 <= valoracion <= 5
                else None
            )

        except (ValueError, TypeError):
            a["valoracion"] = None

        # Normalizar número de opiniones
        try:
            opiniones = int(a.get("num_opiniones"))

            a["num_opiniones"] = (
                opiniones if opiniones >= 0 else None
            )

        except (ValueError, TypeError):
            a["num_opiniones"] = None

        # 9. Generar identificador único mediante SHA256

        a["id"] = hashlib.sha256(
            a["url"].encode("utf-8")
        ).hexdigest()

        # 10. Evitar productos duplicados

        if a["id"] in self.vistos:
            raise DropItem("Duplicado: " + a["url"])

        self.vistos.add(a["id"])

        return item
