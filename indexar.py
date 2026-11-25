
"""Crear un índice de Elasticsearch y cargar productos desde archivos JSONL."""

import argparse
import json
from pathlib import Path

from elasticsearch import Elasticsearch, helpers


MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "similarity": {
            "default": {
                "type": "BM25",
                "k1": 1.2,
                "b": 0.75
            }
        }
    },
    "mappings": {
        "properties": {

            # Campos de búsqueda textual
            "titulo": {
                "type": "text",
                "analyzer": "standard",
                "fields": {
                    "raw": {
                        "type": "keyword",
                        "ignore_above": 256
                    }
                }
            },

            "texto": {
                "type": "text",
                "analyzer": "standard"
            },

            # Información comercial
            "precio": {
                "type": "scaled_float",
                "scaling_factor": 100
            },

            "moneda": {"type": "keyword"},
            "marca": {"type": "keyword"},
            "vendedor": {"type": "keyword"},
            "disponibilidad": {"type": "keyword"},

            # Clasificación
            "categorias": {"type": "keyword"},
            "categoria": {"type": "keyword"},

            # Identificadores del producto
            "ean": {"type": "keyword"},
            "mpn": {"type": "keyword"},

            # Valoraciones
            "valoracion": {"type": "float"},
            "num_opiniones": {"type": "integer"},

            # Información de origen
            "url": {"type": "keyword"},
            "fuente": {"type": "keyword"},

            # Imagen para la interfaz web
            "imagen": {
                "type": "keyword",
                "index": False,
                "doc_values": False
            }
        }
    }
}


def acciones(path, index):
    """Generar operaciones de indexación desde un archivo JSONL."""

    with open(path, encoding="utf-8") as f:

        for linea in f:

            if not linea.strip():
                continue

            doc = json.loads(linea)

            identificador = doc.pop("id")

            yield {
                "_index": index,
                "_id": identificador,
                "_source": doc
            }


def main():

    ap = argparse.ArgumentParser(
        description="Indexar productos en Elasticsearch"
    )

    ap.add_argument(
        "jsonl",
        nargs="+",
        help="Uno o varios archivos JSONL"
    )

    ap.add_argument(
        "--host",
        default="http://localhost:9200"
    )

    ap.add_argument(
        "--index",
        default="componentes_v2"
    )

    ap.add_argument(
        "--recreate",
        action="store_true"
    )

    a = ap.parse_args()

    # 1. Comprobar archivos

    for archivo in a.jsonl:

        if not Path(archivo).is_file():
            raise FileNotFoundError(archivo)

    # 2. Conectar con Elasticsearch

    es = Elasticsearch(a.host)

    if not es.ping():
        raise ConnectionError(
            "No se pudo conectar con Elasticsearch"
        )

    print("Conexión con Elasticsearch correcta")

    # 3. Crear o recrear el índice

    if a.recreate and es.indices.exists(index=a.index):

        es.indices.delete(index=a.index)

        print(f"Índice eliminado: {a.index}")

    if not es.indices.exists(index=a.index):

        es.indices.create(
            index=a.index,
            **MAPPING
        )

        print(f"Índice creado: {a.index}")

    # 4. Indexar archivos

    total_indexados = 0
    total_errores = 0

    for archivo in a.jsonl:

        print(f"\nProcesando: {archivo}")

        ok, errores = helpers.bulk(
            es,
            acciones(archivo, a.index),
            stats_only=False,
            raise_on_error=False
        )

        total_indexados += ok
        total_errores += len(errores)

        print(f"Documentos procesados: {ok}")
        print(f"Errores: {len(errores)}")

        for error in errores[:5]:
            print(error)

    # 5. Actualizar el índice

    es.indices.refresh(index=a.index)

    total_documentos = es.count(
        index=a.index
    )["count"]

    # 6. Mostrar resultados

    print("\n" + "=" * 45)
    print("RESULTADO DE LA INDEXACIÓN")
    print("=" * 45)

    print(f"Índice: {a.index}")
    print(f"Archivos procesados: {len(a.jsonl)}")
    print(f"Operaciones correctas: {total_indexados}")
    print(f"Errores totales: {total_errores}")
    print(f"Documentos en Elasticsearch: {total_documentos}")

    if total_errores:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
