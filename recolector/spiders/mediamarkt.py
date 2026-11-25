"""Spider for https://www.mediamarkt.es/ driven by XML sitemaps.
Usage:
    scrapy crawl mediamarkt -s CLOSESPIDER_ITEMCOUNT=50 -O recursos.jsonl
    scrapy crawl mediamarkt -a slug="tarjeta grafica" -a max_sitemaps=2 -O recursos.jsonl
    scrapy crawl mediamarkt -a category="Tarjetas gráficas" -a limit=300 -O recursos.jsonl
Scope options:
    per_category: maximum accepted products per category in multicategory mode.
    max_candidates: maximum candidate URLs per group in multicategory mode.
    slug: words that must appear in the product URL.
    category: text that must appear in the product breadcrumb.
    limit: maximum number of product URLs to request.
    max_sitemaps: maximum number of product sitemaps to read.
"""
import json
import math
from collections import Counter
import re
import unicodedata
import scrapy
from scrapy.exceptions import CloseSpider
from scrapy.spiders import SitemapSpider
from recolector.items import RecolectorItem
from recolector.pipelines import normalizar_categoria

CATEGORIAS_BUSQUEDA = {
    "Tarjetas gráficas": ["tarjeta-grafica"],
    "Procesadores": ["procesador"],
    "Placas base": ["placa-base"],
    "Memoria RAM": ["memoria-ram"],
    "Almacenamiento": ["disco-duro", "ssd"],
    "Fuentes de alimentación": ["fuente-de-alimentacion", "fuente-alimentacion"],
    "Cajas de PC": ["caja-pc", "torre-pc", "caja-atx"],
    "Refrigeración": ["refrigeracion", "ventilador-cpu", "disipador"],
}

# ==========================================
# 1. FUNCIONES AUXILIARES
# ==========================================
def normalize_text(texto):
    """Normaliza mayúsculas, espacios y acentos."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )
    return " ".join(texto.lower().split())
def parse_price_es(texto):
    """'79,99€' -> 79.99; '1.059,99 €' -> 1059.99."""
    if not texto:
        return None
    t = texto.replace("\u00a0", " ").replace("\u202f", " ")
    m = re.search(
        r"(\d{1,3}(?:**\\.**\d{3})+|\d+)(?:,(\d{1,2}|[–-]))?\s*€",
        t
    )
    if not m:
        return None
    euros = m.group(1).replace(".", "")
    cents = (
        m.group(2)
        if (m.group(2) or "").isdigit()
        else "0"
    )
    return float(f"{euros}.{cents.ljust(2, '0')}")
def parse_price_machine(valor):
    """Convierte precios de JSON-LD o etiquetas meta."""
    if valor in (None, ""):
        return None
    try:
        return float(str(valor).strip().replace(",", "."))
    except (ValueError, TypeError):
        return parse_price_es(str(valor))
# ==========================================
# 2. CONFIGURACIÓN DEL SPIDER
# ==========================================
class MediamarktSpider(SitemapSpider):
    name = "mediamarkt"
    allowed_domains = ["mediamarkt.es"]
    sitemap_urls = [
        "https://www.mediamarkt.es/sitemaps/sitemap-index.xml"
    ]
    sitemap_follow = [r"productdetailspages"]
    sitemap_rules = [("", "parse_product")]
    custom_settings = {
        "HTTPERROR_ALLOWED_CODES": [403, 429]
    }
    def __init__(
        self,
        slug=None,
        category=None,
        limit=None,
        max_sitemaps=None,
        per_category=50,
        max_candidates=150,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.slug_words = normalize_text(slug).split()
        self.category = normalize_text(category)
        self.limit = int(limit) if limit else None
        self.max_sitemaps = (
            int(max_sitemaps) if max_sitemaps else None
        )
        self.sitemaps_seen = 0
        self.requested = 0
        self.blocked = 0
        self.per_category = int(per_category)
        self.max_candidates = int(max_candidates)
        if min(self.per_category, self.max_candidates) <= 0:
            raise ValueError("Los límites deben ser positivos")
        self.candidatos = Counter()
        self.productos_validos = Counter()
        self.urls_validas = set()
        self.multicategoria = not slug and not category
    # ==========================================
    # 3. DESCUBRIMIENTO DE PRODUCTOS
    # ==========================================
    def sitemap_filter(self, entries):
        for e in entries:
            loc = e["loc"]
            # Procesar sitemaps secundarios
            if loc.endswith(".xml"):
                if (
                    self.max_sitemaps
                    and "productdetailspages" in loc
                ):
                    if self.sitemaps_seen >= self.max_sitemaps:
                        continue
                    self.sitemaps_seen += 1
                yield e
                continue
            if self.limit and self.requested >= self.limit:
                return
            url_normalizada = normalize_text(loc)
            if self.multicategoria:
                disponibles = [
                    categoria for categoria, palabras in CATEGORIAS_BUSQUEDA.items()
                    if any(palabra in url_normalizada for palabra in palabras)
                    and self.candidatos[categoria] < self.max_candidates
                    and self.productos_validos[categoria] < self.per_category
                ]
                if not disponibles:
                    continue
                categoria = min(disponibles, key=lambda c: self.candidatos[c])
                self.candidatos[categoria] += 1
            elif self.slug_words and not all(w in url_normalizada for w in self.slug_words):
                continue
            self.requested += 1
            yield e

    # ==========================================
    # 4. EXTRAER INFORMACIÓN DEL PRODUCTO
    # ==========================================
    def parse_product(self, response):
        # Control de bloqueos
        if response.status in (403, 429):
            self.blocked += 1
            self.logger.warning(
                "Blocked (%s) at %s",
                response.status,
                response.url
            )
            if self.blocked >= 5:
                raise CloseSpider("blocked_by_site")
            return
        # Recuperar producto desde JSON-LD
        ld = self._json_ld(response, "Product")
        offers = ld.get("offers") or {}
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        if not isinstance(offers, dict):
            offers = {}
        # Título
        titulo = (
            ld.get("name")
            or " ".join(response.css("h1 ::text").getall())
            or response.css(
                "meta[property='og:title']::attr(content)"
            ).get("")
        )
        # Categorías reales
        categorias = self._breadcrumb(response)
        categoria_normalizada = normalizar_categoria(categorias)
        if self.multicategoria:
            if categoria_normalizada not in CATEGORIAS_BUSQUEDA:
                return
            if self.productos_validos[categoria_normalizada] >= self.per_category:
                return
        # Filtrar utilizando las categorías reales
        # y no solamente las palabras de la URL.
        if self.category and not any(
            self.category in normalize_text(c)
            for c in categorias
        ):
            self.logger.debug(
                "Producto fuera de categoría: %s",
                titulo
            )
            return
        # Precio desde JSON-LD
        precio = parse_price_machine(offers.get("price"))
        if precio is None:
            precio = parse_price_machine(offers.get("lowPrice"))
        # Alternativa: etiquetas meta
        if precio is None:
            precio = parse_price_machine(
                response.css(
                    "meta[property='product:price:amount']::attr(content), "
                    "meta[itemprop='price']::attr(content)"
                ).get()
            )
        # Evitar asignar precios incorrectos
        if precio is None:
            self.logger.warning(
                "No se encontró un precio fiable: %s",
                response.url
            )
            return
        # Descripción
        texto = (
            ld.get("description")
            or response.css(
                "meta[name='description']::attr(content)"
            ).get()
            or response.css(
                "meta[property='og:description']::attr(content)"
            ).get("")
        )
        # Marca desde JSON-LD
        marca = ld.get("brand")
        if isinstance(marca, dict):
            marca = marca.get("name")
        # Alternativa: etiquetas HTML
        if not marca:
            marca = response.css(
                "meta[property='product:brand']::attr(content), "
                "meta[property='og:brand']::attr(content), "
                "meta[itemprop='brand']::attr(content), "
                "[itemprop='brand'] ::text"
            ).get("")
        if not marca:
            self.logger.warning(
                "No se encontró la marca: %s",
                titulo
            )
        # Imagen principal
        imagenes = ld.get("image") or []
        if isinstance(imagenes, list):
            imagen = imagenes[0] if imagenes else None
        elif isinstance(imagenes, str):
            imagen = imagenes
        else:
            imagen = None
        # Valoraciones
        rating = ld.get("aggregateRating") or {}
        # Disponibilidad
        disponibilidad = offers.get("availability")
        if disponibilidad:
            disponibilidad = disponibilidad.rsplit("/", 1)[-1]
        # Vendedor
        vendedor = offers.get("seller") or {}
        if isinstance(vendedor, dict):
            vendedor = vendedor.get("name")
        # Generar documento
        if self.multicategoria:
            if not titulo or not titulo.strip():
                return
            if precio is None or not math.isfinite(precio) or precio <= 0:
                return
            if response.url in self.urls_validas:
                return
            self.urls_validas.add(response.url)
            self.productos_validos[categoria_normalizada] += 1
            self.logger.info("%s: %s/%s productos", categoria_normalizada,
                             self.productos_validos[categoria_normalizada], self.per_category)
        yield RecolectorItem(
            titulo=titulo,
            precio=precio,
            moneda=offers.get("priceCurrency") or "EUR",
            texto=texto,
            marca=marca or "",
            categorias=categorias,
            url=response.url,
            fuente="mediamarkt.es",
            # Nuevos campos
            imagen=imagen,
            disponibilidad=disponibilidad,
            valoracion=rating.get("ratingValue"),
            num_opiniones=rating.get("reviewCount"),
            ean=ld.get("gtin13") or ld.get("gtin"),
            mpn=ld.get("mpn"),
            vendedor=vendedor or None,
        )
    # ==========================================
    # 5. RECORRER OBJETOS JSON-LD
    # ==========================================
    @staticmethod
    def _json_ld_all(response):
        for raw in response.css(
            "script[type='application/ld+json']::text"
        ).getall():
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            stack = (
                list(data)
                if isinstance(data, list)
                else [data]
            )
            while stack:
                d = stack.pop()
                if isinstance(d, dict):
                    yield d
                    # Recorrer objetos anidados:
                    # BuyAction, Product, @graph, etc.
                    for valor in d.values():
                        if isinstance(valor, (dict, list)):
                            stack.append(valor)
                elif isinstance(d, list):
                    stack.extend(d)
    # ==========================================
    # 6. BUSCAR UN TIPO DE OBJETO JSON-LD
    # ==========================================
    def _json_ld(self, response, tipo):
        for d in self._json_ld_all(response):
            t = d.get("@type")
            if t == tipo or (
                isinstance(t, list) and tipo in t
            ):
                return d
        return {}
    # ==========================================
    # 7. EXTRAER CATEGORÍAS REALES
    # ==========================================
    def _breadcrumb(self, response):
        bc = self._json_ld(response, "BreadcrumbList")
        categorias = []
        elementos = sorted(
            bc.get("itemListElement", []) or [],
            key=lambda x: x.get("position", 0)
        )
        for el in elementos:
            item = el.get("item")
            nombre = el.get("name")
            if isinstance(item, dict):
                nombre = nombre or item.get("name")
                url = item.get("@id") or item.get("url") or ""
            elif isinstance(item, str):
                url = item
            else:
                url = ""
            # Excluir el propio producto
            if "/product/" in url:
                continue
            if not nombre:
                continue
            nombre = nombre.strip()
            # Excluir la página de inicio
            if normalize_text(nombre) in ("home", "inicio"):
                continue
            # Evitar categorías duplicadas
            if nombre and nombre not in categorias:
                categorias.append(nombre)
        if not categorias:
            self.logger.warning(
                "No se encontraron categorías: %s",
                response.url
            )
        return categorias
