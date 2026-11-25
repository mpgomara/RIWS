
"""Spider for https://www.ldlc.com/en/

Usage (from the project root):
    scrapy crawl ldlc -O recursos.jsonl
    scrapy crawl ldlc -a max_pages=3 -O recursos.jsonl
    scrapy crawl ldlc -a category=URL1,URL2 -a query="rtx 5070" -O recursos.jsonl

NOTE: robots.txt disallows /en/search/.
Scope is controlled with category URLs and local keyword filtering.
"""

import json
import re

import scrapy

from recolector.items import RecolectorItem


PRODUCT_RE = re.compile(r"/product/PB\d+\.html")


def parse_price(texto):
    """'819€95' -> 819.95; '1 059€95' -> 1059.95."""
    if not texto:
        return None

    t = texto.replace("\u00a0", " ").replace("\u202f", " ")

    m = re.search(r"(\d[\d ]*)€(\d{1,2})(?!\d)", t)

    if not m:
        m = re.search(r"(\d[\d ]*)[.,](\d{1,2})(?!\d)", t)

    if m:
        return float(
            f"{m.group(1).replace(' ', '')}.{m.group(2).ljust(2, '0')}"
        )

    m = re.search(r"(\d[\d ]*)", t)

    return float(m.group(1).replace(" ", "")) if m else None


class LdlcSpider(scrapy.Spider):

    name = "ldlc"
    allowed_domains = ["ldlc.com"]

    default_category = (
        "https://www.ldlc.com/en/computing/"
        "components/graphics-card/c4684/"
    )

    def __init__(
        self,
        category=None,
        query=None,
        max_pages=None,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)

        self.start_urls = [
            u.strip()
            for u in (category or self.default_category).split(",")
            if u.strip()
        ]

        self.query = (query or "").lower().split()
        self.max_pages = int(max_pages) if max_pages else None

    # ==========================================
    # 1. RECORRER PÁGINAS DEL CATÁLOGO
    # ==========================================

    def parse(self, response):

        page = response.meta.get("page", 1)
        n_prod = 0

        items = response.css("li.pdt-item")
        entries = []

        for li in items:

            href = li.css(
                ".title-3 a::attr(href), h3 a::attr(href)"
            ).get()

            nombre = " ".join(
                li.css(".title-3 a ::text, h3 a ::text").getall()
            )

            desc = " ".join(
                li.css(".pdt-desc ::text, .desc ::text").getall()
            )

            if href:
                entries.append((href, nombre, desc))

        # Alternativa si no encontramos productos
        # mediante los selectores anteriores.

        if not entries:

            seen = set()

            for href in response.css("a::attr(href)").getall():

                if PRODUCT_RE.search(href) and href not in seen:

                    seen.add(href)
                    entries.append((href, "", ""))

        for href, nombre, desc in entries:

            if self.query and nombre:

                hay = (nombre + " " + desc).lower()

                if not all(w in hay for w in self.query):
                    continue

            n_prod += 1

            yield response.follow(
                href,
                callback=self.parse_product,
                meta={
                    "desc_corta": " ".join(desc.split()),
                    "listado": response.url,
                },
            )

        # Paginación

        if n_prod == 0 and not entries:
            return

        if self.max_pages and page >= self.max_pages:
            return

        for href in response.css("a::attr(href)").getall():

            m = re.search(r"/page(\d+)/?$", href)

            if m and int(m.group(1)) == page + 1:

                yield response.follow(
                    href,
                    callback=self.parse,
                    meta={"page": page + 1},
                )

                break

    # ==========================================
    # 2. EXTRAER INFORMACIÓN DEL PRODUCTO
    # ==========================================

    def parse_product(self, response):

        ld = self._json_ld_product(response)

        offers = ld.get("offers") or {}

        if isinstance(offers, list):
            offers = offers[0] if offers else {}

        # Nombre

        titulo = (
            ld.get("name")
            or " ".join(response.css("h1 ::text").getall())
            or response.css(
                "meta[property='og:title']::attr(content)"
            ).get("")
        )

        # Precio

        precio = None

        if offers.get("price") not in (None, ""):
            precio = parse_price(str(offers["price"]))

        if precio is None:

            precio = parse_price(
                response.css(
                    "meta[property='product:price:amount']::attr(content)"
                ).get()
            )

        if precio is None:

            for sel in (
                "aside .price ::text",
                ".price .price ::text",
                ".price ::text"
            ):

                precio = parse_price(
                    "".join(response.css(sel).getall())
                )

                if precio is not None:
                    break

        # Descripción

        larga = " ".join(
            response.css(
                "#product-description ::text, "
                ".product-description ::text, "
                "#description ::text"
            ).getall()
        )

        if not larga.strip():

            larga = (
                ld.get("description")
                or response.css(
                    "meta[name='description']::attr(content)"
                ).get("")
            )

        texto = " ".join(
            x for x in (
                response.meta.get("desc_corta", ""),
                larga
            )
            if x and x.strip()
        )

        # Marca

        marca = ld.get("brand")

        if isinstance(marca, dict):
            marca = marca.get("name")

        # Categorías reales extraídas del JSON-LD

        categorias = self._breadcrumb(response)

        if not categorias:
            self.logger.warning(
                "No se encontraron categorías: %s",
                response.url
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

        yield RecolectorItem(
            titulo=titulo,
            precio=precio,
            moneda=offers.get("priceCurrency") or "EUR",
            texto=texto,
            marca=marca or "",
            categorias=categorias,
            url=response.url,
            fuente="ldlc.com",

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
    # 3. EXTRAER JSON-LD DEL PRODUCTO
    # ==========================================

    @staticmethod
    def _json_ld_product(response):

        for raw in response.css(
            "script[type='application/ld+json']::text"
        ).getall():

            try:
                data = json.loads(raw)
            except ValueError:
                continue

            elementos = data if isinstance(data, list) else [data]

            for d in elementos:

                if (
                    isinstance(d, dict)
                    and d.get("@type") == "Product"
                ):
                    return d

        return {}

    # ==========================================
    # 4. EXTRAER CATEGORÍAS REALES DEL PRODUCTO
    # ==========================================

    @staticmethod
    def _breadcrumb(response):

        for raw in response.css(
            "script[type='application/ld+json']::text"
        ).getall():

            try:
                data = json.loads(raw)
            except ValueError:
                continue

            elementos = data if isinstance(data, list) else [data]

            for elemento in elementos:

                if not isinstance(elemento, dict):
                    continue

                if elemento.get("@type") != "BreadcrumbList":
                    continue

                categorias = []

                items = sorted(
                    elemento.get("itemListElement", []),
                    key=lambda x: x.get("position", 0)
                )

                for entrada in items:

                    item = entrada.get("item", {})

                    if not isinstance(item, dict):
                        continue

                    nombre = item.get("name", "")
                    url = item.get("@id", "")

                    # Excluir el propio producto de las categorías

                    if "/product/" in url:
                        continue

                    if nombre:

                        nombre = nombre.strip()

                        if nombre and nombre not in categorias:
                            categorias.append(nombre)

                return categorias

        return []
