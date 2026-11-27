import os
import time
import threading

from pathlib import Path
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI

from .preparar_recomendacion import (
    recuperar_candidatos,
    generar_peticion
)

from .procesar_recomendacion import (
    procesar_recomendacion
)


BASE_URL = "https://inference.irlab.org/v1"

CARPETA = Path(__file__).parent
CARPETA_SOLICITUDES = CARPETA / "solicitudes"

POLL_SECONDS = 15
TIEMPO_MAXIMO = 600

# Limitar las solicitudes simultáneas al LLM
executor = ThreadPoolExecutor(max_workers=1)

solicitudes = {}
bloqueo = threading.Lock()


def actualizar_estado(solicitud_id, **datos):

    with bloqueo:
        solicitudes[solicitud_id].update(datos)


def consultar_solicitud(solicitud_id):

    with bloqueo:

        solicitud = solicitudes.get(solicitud_id)

        return solicitud.copy() if solicitud else None


def ejecutar_batch(carpeta):

    api_key = os.environ.get("IRLAB_API_KEY")

    if not api_key:
        raise RuntimeError(
            "No se ha configurado el token de IRLab."
        )

    client = OpenAI(
        api_key=api_key,
        base_url=BASE_URL,
        timeout=60,
        max_retries=0
    )

    archivo_entrada = carpeta / "input.jsonl"
    archivo_salida = carpeta / "output.jsonl"

    with archivo_entrada.open("rb") as archivo:

        subido = client.files.create(
            file=archivo,
            purpose="batch"
        )

    batch = client.batches.create(
        input_file_id=subido.id,
        endpoint="/v1/chat/completions",
        completion_window="24h"
    )

    estados_terminales = {
        "completed",
        "failed",
        "cancelled",
        "expired"
    }

    inicio = time.monotonic()

    while batch.status not in estados_terminales:

        if time.monotonic() - inicio > TIEMPO_MAXIMO:

            try:
                client.batches.cancel(batch.id)
            except Exception:
                pass

            raise TimeoutError(
                "IRLab ha superado el tiempo máximo de espera."
            )

        time.sleep(POLL_SECONDS)

        batch = client.batches.retrieve(batch.id)

    if batch.status != "completed":

        raise RuntimeError(
            f"El procesamiento terminó con estado: {batch.status}"
        )

    if not batch.output_file_id:

        raise RuntimeError(
            "IRLab no devolvió un archivo de resultados."
        )

    salida = client.files.content(
        batch.output_file_id
    ).text

    archivo_salida.write_text(
        salida,
        encoding="utf-8"
    )


def ejecutar_recomendacion(
    solicitud_id,
    consulta,
    categoria,
    presupuesto
):

    try:

        carpeta = CARPETA_SOLICITUDES / solicitud_id

        carpeta.mkdir(
            parents=True,
            exist_ok=True
        )

        actualizar_estado(
            solicitud_id,
            estado="recuperando_productos"
        )

        candidatos = recuperar_candidatos(
            categoria,
            presupuesto
        )

        if not candidatos:

            actualizar_estado(
                solicitud_id,
                estado="completado",
                resultado={
                    "recomendacion_principal": None,
                    "alternativas": [],
                    "conclusion": (
                        "No se encontraron productos disponibles "
                        "dentro del presupuesto indicado."
                    ),
                    "limitaciones": [],
                    "tokens": {
                        "entrada": 0,
                        "salida": 0,
                        "total": 0
                    }
                }
            )

            return

        generar_peticion(
            consulta,
            categoria,
            presupuesto,
            candidatos,
            archivo_salida=carpeta / "input.jsonl",
            archivo_candidatos=carpeta / "candidatos.json"
        )

        actualizar_estado(
            solicitud_id,
            estado="generando_recomendacion"
        )

        ejecutar_batch(carpeta)

        actualizar_estado(
            solicitud_id,
            estado="procesando_respuesta"
        )

        resultado = procesar_recomendacion(
            archivo_respuesta=carpeta / "output.jsonl",
            archivo_candidatos=carpeta / "candidatos.json"
        )

        actualizar_estado(
            solicitud_id,
            estado="completado",
            resultado=resultado
        )

    except Exception as error:

        print(
            f"Error en solicitud {solicitud_id}: {error}"
        )

        actualizar_estado(
            solicitud_id,
            estado="error",
            error="No se pudo generar la recomendación."
        )


def crear_solicitud(consulta, categoria, presupuesto):

    solicitud_id = uuid4().hex

    with bloqueo:

        # Evitar acumular peticiones y consumir tokens sin control
        estados_finales = {"completado", "error"}

        if any(
            solicitud["estado"] not in estados_finales
            for solicitud in solicitudes.values()
        ):
            raise RuntimeError(
                "Ya hay una recomendación en proceso."
            )

        solicitudes[solicitud_id] = {
            "id": solicitud_id,
            "estado": "pendiente",
            "resultado": None,
            "error": None
        }

    executor.submit(
        ejecutar_recomendacion,
        solicitud_id,
        consulta,
        categoria,
        presupuesto
    )

    return solicitud_id