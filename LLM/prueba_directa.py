import os
import getpass
from openai import OpenAI

api_key = os.environ.get("IRLAB_API_KEY") or getpass.getpass("Token: ")

client = OpenAI(
    api_key=api_key,
    base_url="https://inference.irlab.org/v1",
    timeout=30,
    max_retries=0
)

try:
    respuesta = client.chat.completions.create(
        model="Llama-4-Scout-17B-16E-Instruct-Q8_0-00001-of-00003.gguf",
        messages=[
            {
                "role": "user",
                "content": "Responde únicamente con la palabra OK."
            }
        ],
        temperature=0,
        max_tokens=10
    )

    print("Respuesta:", respuesta.choices[0].message.content)
    print("Consumo:", respuesta.usage)

except Exception as error:
    print("Error:", error)