
import math
import os
import sys

from pathlib import Path
from flask import Flask, jsonify, request, render_template
from elasticsearch import Elasticsearch


# Permitir importar los módulos de la carpeta LLM
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))


from LLM.servicio_recomendacion import (
    crear_solicitud,
    consultar_solicitud
)


app = Flask(__name__)

es = Elasticsearch("http://localhost:9200")
INDICE = "componentes_v2"


# ==========================================
# 1. PÁGINA PRINCIPAL
# ==========================================

@app.route("/")
def inicio():
    return render_template("index.html")


# ==========================================
# 2. OBTENER VALORES PARA LOS FILTROS
# ==========================================

def obtener_valores(campo, limite=1000):

    respuesta = es.search(
        index=INDICE,
        size=0,
        aggs={
            "valores": {
                "terms": {
                    "field": campo,
                    "size": limite
                }
            }
        }
    )

    return sorted(
        item["key"]
        for item in respuesta["aggregations"]["valores"]["buckets"]
        if item["key"]
    )


# ==========================================
# 3. OBTENER CATEGORÍAS
# ==========================================

@app.route("/api/categorias", methods=["GET"])
def obtener_categorias():

    try:
        return jsonify({
            "categorias": obtener_valores("categoria")
        })

    except Exception:
        app.logger.exception("Error obteniendo categorías")

        return jsonify({
            "error": "No se pudieron obtener las categorías"
        }), 503


# ==========================================
# 4. OBTENER MARCAS
# ==========================================

@app.route("/api/marcas", methods=["GET"])
def obtener_marcas():

    try:
        return jsonify({
            "marcas": obtener_valores("marca")
        })

    except Exception:
        app.logger.exception("Error obteniendo marcas")

        return jsonify({
            "error": "No se pudieron obtener las marcas"
        }), 503


# ==========================================
# 5. OBTENER TIENDAS
# ==========================================

@app.route("/api/tiendas", methods=["GET"])
def obtener_tiendas():

    try:
        return jsonify({
            "tiendas": obtener_valores("fuente")
        })

    except Exception:
        app.logger.exception("Error obteniendo tiendas")

        return jsonify({
            "error": "No se pudieron obtener las tiendas"
        }), 503


# ==========================================
# 6. BUSCAR PRODUCTOS
# ==========================================

@app.route("/api/productos", methods=["GET"])
def buscar_productos():

    # Parámetros de búsqueda

    consulta = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()
    marca = request.args.get("marca", "").strip()
    fuente = request.args.get("fuente", "").strip()

    orden = request.args.get("orden", "relevancia")

    try:

        # Validar precios y paginación

        try:
            precio_min = request.args.get("precio_min")
            precio_max = request.args.get("precio_max")

            precio_min = (
                float(precio_min)
                if precio_min not in (None, "")
                else None
            )

            precio_max = (
                float(precio_max)
                if precio_max not in (None, "")
                else None
            )

            pagina = int(request.args.get("pagina", 1))
            limite = int(request.args.get("limite", 20))

        except (ValueError, TypeError):
            return jsonify({
                "error": "Parámetros numéricos inválidos"
            }), 400

        for precio in (precio_min, precio_max):

            if precio is not None and (
                not math.isfinite(precio) or precio < 0
            ):
                return jsonify({
                    "error": "El precio debe ser un número válido y positivo o cero"
                }), 400

        if (
            precio_min is not None
            and precio_max is not None
            and precio_min > precio_max
        ):
            return jsonify({
                "error": "El precio mínimo supera al máximo"
            }), 400

        if pagina < 1 or not 1 <= limite <= 100:
            return jsonify({
                "error": "Paginación inválida"
            }), 400

        desplazamiento = (pagina - 1) * limite

        if desplazamiento + limite > 10000:
            return jsonify({
                "error": "Se ha superado el límite de paginación"
            }), 400

        # ==================================
        # FILTROS
        # ==================================

        filtros = []

        if categoria:
            filtros.append({
                "term": {"categoria": categoria}
            })

        if marca:
            filtros.append({
                "term": {"marca": marca.upper()}
            })

        if fuente:
            filtros.append({
                "term": {"fuente": fuente}
            })

        # Filtro por rango de precios

        rango = {}

        if precio_min is not None:
            rango["gte"] = precio_min

        if precio_max is not None:
            rango["lte"] = precio_max

        if rango:
            filtros.append({
                "range": {"precio": rango}
            })

        # ==================================
        # BÚSQUEDA TEXTUAL MEDIANTE BM25
        # ==================================

        if consulta:

            busqueda = {
                "multi_match": {
                    "query": consulta,
                    "fields": [
                        "titulo^3",
                        "texto",
                        "marca^2"
                    ],
                    "type": "best_fields"
                }
            }

        else:
            busqueda = {"match_all": {}}

        # ==================================
        # ORDENACIÓN
        # ==================================

        opciones_orden = {

            "relevancia": [
                {"_score": "desc"},
                {"url": "asc"}
            ],

            "precio_asc": [
                {"precio": "asc"},
                {"url": "asc"}
            ],

            "precio_desc": [
                {"precio": "desc"},
                {"url": "asc"}
            ],

            "valoracion": [
                {
                    "valoracion": {
                        "order": "desc",
                        "missing": "_last"
                    }
                },
                {"url": "asc"}
            ]
        }

        if orden not in opciones_orden:
            return jsonify({
                "error": "Opción de ordenación inválida"
            }), 400

        # ==================================
        # CONSULTA A ELASTICSEARCH
        # ==================================

        respuesta = es.search(
            index=INDICE,
            query={
                "bool": {
                    "must": [busqueda],
                    "filter": filtros
                }
            },
            sort=opciones_orden[orden],
            from_=desplazamiento,
            size=limite,
            track_total_hits=True,
            track_scores=True
        )

        # ==================================
        # PREPARAR RESULTADOS
        # ==================================

        productos = []

        for resultado in respuesta["hits"]["hits"]:

            producto = dict(resultado["_source"])

            producto["id"] = resultado["_id"]
            producto["score"] = resultado["_score"]

            productos.append(producto)

        total = respuesta["hits"]["total"]["value"]

        total_paginas = math.ceil(total / limite)

        return jsonify({
            "total": total,
            "pagina": pagina,
            "limite": limite,
            "total_paginas": total_paginas,
            "productos": productos
        })

    except Exception:

        app.logger.exception(
            "Error consultando Elasticsearch"
        )

        return jsonify({
            "error": "No se pudo consultar Elasticsearch"
        }), 503


# ==========================================
# 7. GENERAR RECOMENDACIÓN CON IA
# ==========================================

@app.route("/api/recomendaciones", methods=["POST"])
def generar_recomendacion():

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):

        return jsonify({
            "error": "El cuerpo de la petición debe ser JSON."
        }), 400

    consulta = datos.get("consulta", "")
    categoria = datos.get("categoria", "")

    # Validar consulta y categoría

    if not isinstance(consulta, str) or not isinstance(categoria, str):

        return jsonify({
            "error": "Consulta o categoría inválida."
        }), 400

    consulta = consulta.strip()
    categoria = categoria.strip()

    if not consulta or not categoria:

        return jsonify({
            "error": "Debes indicar una consulta y una categoría."
        }), 400

    if len(consulta) > 1000:

        return jsonify({
            "error": "La consulta es demasiado larga."
        }), 400

    # Validar presupuesto

    try:

        presupuesto = float(datos.get("presupuesto"))

    except (ValueError, TypeError, OverflowError):

        return jsonify({
            "error": "El presupuesto no es válido."
        }), 400

    if not math.isfinite(presupuesto) or presupuesto <= 0:

        return jsonify({
            "error": "El presupuesto debe ser mayor que cero."
        }), 400

    # Comprobar configuración del servicio de IA

    if not os.environ.get("IRLAB_API_KEY"):

        return jsonify({
            "error": "El servicio de IA no está configurado."
        }), 503

    # Crear solicitud en segundo plano

    try:

        solicitud_id = crear_solicitud(
            consulta,
            categoria,
            presupuesto
        )

        return jsonify({
            "id": solicitud_id,
            "estado": "pendiente"
        }), 202

    except RuntimeError as error:

        return jsonify({
            "error": str(error)
        }), 429

    except Exception:

        app.logger.exception(
            "Error creando la recomendación"
        )

        return jsonify({
            "error": "No se pudo iniciar la recomendación."
        }), 500


# ==========================================
# 8. CONSULTAR ESTADO DE LA RECOMENDACIÓN
# ==========================================

@app.route(
    "/api/recomendaciones/<solicitud_id>",
    methods=["GET"]
)
def obtener_recomendacion(solicitud_id):

    solicitud = consultar_solicitud(solicitud_id)

    if solicitud is None:

        return jsonify({
            "error": "La solicitud no existe."
        }), 404

    return jsonify(solicitud)


# ==========================================
# 9. INICIAR SERVIDOR
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000,
        threaded=True,
        use_reloader=False
    )
