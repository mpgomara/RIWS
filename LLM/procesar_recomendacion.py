import json
import re
from pathlib import Path


CARPETA = Path(__file__).parent

ARCHIVO_RESPUESTA = CARPETA / "output.jsonl"
ARCHIVO_CANDIDATOS = CARPETA / "candidatos.json"
ARCHIVO_RESULTADO = CARPETA / "recomendacion.json"


def limpiar_respuesta(texto):

    texto = texto.strip()

    # Eliminar los bloques Markdown generados por el LLM
    texto = re.sub(
        r"^```(?:json)?\s*",
        "",
        texto,
        flags=re.IGNORECASE
    )

    texto = re.sub(r"\s*```$", "", texto)

    return texto.strip()


def obtener_respuesta(archivo=ARCHIVO_RESPUESTA):

    with archivo.open("r", encoding="utf-8") as f:

        for linea in f:

            registro = json.loads(linea)

            if registro.get("custom_id") != "recomendacion_001":
                continue

            respuesta = registro.get("response") or {}

            if registro.get("error") or respuesta.get("status_code") != 200:
                raise ValueError("El LLM devolvió un error.")

            cuerpo = respuesta["body"]

            contenido = cuerpo["choices"][0]["message"]["content"]

            contenido = limpiar_respuesta(contenido)

            resultado = json.loads(contenido)

            if not isinstance(resultado, dict):
                raise ValueError("La respuesta no es un objeto JSON.")

            return resultado, cuerpo.get("usage", {})

    raise ValueError("No se encontró la recomendación.")


def cargar_candidatos(archivo=ARCHIVO_CANDIDATOS):

    with archivo.open("r", encoding="utf-8") as f:
        candidatos = json.load(f)

    return {
        producto["referencia"]: producto
        for producto in candidatos
    }


def completar_producto(recomendacion, candidatos):

    if recomendacion is None:
        return None

    if not isinstance(recomendacion, dict):
        raise ValueError("Formato de recomendación incorrecto.")

    referencia = recomendacion.get("referencia")

    if referencia not in candidatos:
        raise ValueError(
            f"Referencia desconocida: {referencia}"
        )

    justificacion = recomendacion.get("justificacion")

    if not isinstance(justificacion, str) or not justificacion.strip():
        raise ValueError("Justificación incorrecta o vacía.")

    producto = candidatos[referencia].copy()

    producto["justificacion"] = justificacion

    return producto


def procesar_recomendacion(
    archivo_respuesta=ARCHIVO_RESPUESTA,
    archivo_candidatos=ARCHIVO_CANDIDATOS
):

    respuesta, uso = obtener_respuesta(archivo_respuesta)

    candidatos = cargar_candidatos(archivo_candidatos)

    principal = completar_producto(
        respuesta.get("recomendacion_principal"),
        candidatos
    )

    alternativas = []
    referencias_utilizadas = set()

    if principal:
        referencias_utilizadas.add(principal["referencia"])

    alternativas_llm = respuesta.get("alternativas", [])

    if not isinstance(alternativas_llm, list):
        raise ValueError("Formato de alternativas incorrecto.")

    for alternativa in alternativas_llm:

        producto = completar_producto(
            alternativa,
            candidatos
        )

        if producto is None:
            continue

        referencia = producto["referencia"]

        if referencia not in referencias_utilizadas:

            alternativas.append(producto)

            referencias_utilizadas.add(referencia)

        if len(alternativas) == 2:
            break

    conclusion = respuesta.get("conclusion", "")
    limitaciones = respuesta.get("limitaciones", [])

    if not isinstance(conclusion, str):
        raise ValueError("Formato de conclusión incorrecto.")

    if not isinstance(limitaciones, list) or not all(
        isinstance(item, str) for item in limitaciones
    ):
        raise ValueError("Formato de limitaciones incorrecto.")

    return {
        "recomendacion_principal": principal,
        "alternativas": alternativas,
        "conclusion": conclusion,
        "limitaciones": limitaciones,
        "tokens": {
            "entrada": uso.get("prompt_tokens", 0),
            "salida": uso.get("completion_tokens", 0),
            "total": uso.get("total_tokens", 0)
        }
    }


def main():

    resultado = procesar_recomendacion()

    with ARCHIVO_RESULTADO.open("w", encoding="utf-8") as f:

        json.dump(
            resultado,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("Recomendación procesada correctamente.")

    principal = resultado["recomendacion_principal"]

    if principal:

        print(f"\nProducto recomendado: {principal['titulo']}")
        print(f"Precio: {principal['precio']} EUR")
        print(f"Tienda: {principal['fuente']}")

    else:
        print("\nNo existe una recomendación principal.")

    print("\nAlternativas:")

    for producto in resultado["alternativas"]:

        print(f"- {producto['titulo']}")
        print(f"  Precio: {producto['precio']} EUR")

    print(f"\nTokens utilizados: {resultado['tokens']['total']}")

    print(f"\nResultado guardado en: {ARCHIVO_RESULTADO}")


if __name__ == "__main__":
    main()