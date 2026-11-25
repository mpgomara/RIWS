
import scrapy


class RecolectorItem(scrapy.Item):

    # Identificación
    id = scrapy.Field()
    titulo = scrapy.Field()
    marca = scrapy.Field()
    ean = scrapy.Field()
    mpn = scrapy.Field()

    # Información comercial
    precio = scrapy.Field()
    moneda = scrapy.Field()
    disponibilidad = scrapy.Field()
    vendedor = scrapy.Field()

    # Descripción y clasificación
    texto = scrapy.Field()
    categorias = scrapy.Field()
    categoria = scrapy.Field()

    # Información adicional
    imagen = scrapy.Field()
    valoracion = scrapy.Field()
    num_opiniones = scrapy.Field()

    # Origen del producto
    url = scrapy.Field()
    fuente = scrapy.Field()
