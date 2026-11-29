# ComponentSearch — Buscador de componentes informáticos

Proyecto académico de la asignatura Recuperación de Información y Web Semántica de la Universidade da Coruña (UDC).

ComponentSearch es un buscador especializado en componentes informáticos que permite consultar y comparar productos de diferentes tiendas mediante Elasticsearch. Además, incorpora un asistente de inteligencia artificial que genera recomendaciones personalizadas a partir de los productos disponibles en el catálogo.

## 1. Funcionalidades

- Recolección automatizada de productos mediante Scrapy.
- Integración de múltiples fuentes de información.
- Normalización y clasificación de productos.
- Indexación y búsqueda textual mediante Elasticsearch y BM25.
- Filtros por categoría, marca, tienda y rango de precios.
- Ordenación por relevancia, precio y valoración.
- Paginación de resultados.
- Visualización de imágenes, precios, disponibilidad y enlaces originales.
- Asistente de inteligencia artificial mediante RAG (Retrieval-Augmented Generation).
- Generación asíncrona de recomendaciones mediante el servicio LLM de IRLab.

## 2. Conjunto de datos

El conjunto de datos incluido en el repositorio contiene productos procedentes de dos tiendas especializadas.

| Fuente | Productos |
|---|---:|
| LDLC | 500 |
| MediaMarkt | 339 |
| **Total** | **839** |

Los productos se clasifican en ocho categorías:

- Almacenamiento.
- Cajas de PC.
- Fuentes de alimentación.
- Memoria RAM.
- Placas base.
- Procesadores.
- Refrigeración.
- Tarjetas gráficas.

Los datos recolectados se almacenan en formato JSONL dentro del directorio `datos/`.

## 3. Tecnologías utilizadas

| Tecnología | Finalidad |
|---|---|
| Python | Desarrollo de la lógica del sistema. |
| Scrapy | Recolección y procesamiento de datos. |
| Elasticsearch | Indexación y recuperación de información. |
| Flask | Servidor web y API REST. |
| HTML, CSS y JavaScript | Interfaz de usuario. |
| OpenAI SDK | Comunicación con el servicio LLM. |
| IRLab | Generación de recomendaciones mediante inteligencia artificial. |
| Docker | Alternativa para ejecutar Elasticsearch. |

## 4. Arquitectura del sistema

El sistema se divide en cinco componentes principales:

1. **Recolección:** extracción de productos desde las fuentes de información.
2. **Procesamiento:** normalización y clasificación de los datos recolectados.
3. **Indexación:** almacenamiento de los productos en Elasticsearch.
4. **Recuperación:** búsqueda, filtrado y ordenación de productos mediante una API REST.
5. **Recomendación:** generación de respuestas personalizadas mediante un LLM utilizando los productos recuperados.

```mermaid
flowchart TD
    A[LDLC] --> C[Scrapy]
    B[MediaMarkt] --> C
    C --> D[Normalización y clasificación]
    D --> E[Archivos JSONL]
    E --> F[Elasticsearch]
    F <--> G[API REST - Flask]
    G <--> H[Buscador tradicional]
    G <--> I[Asistente IA]
    G <--> J[Servicio RAG]
    J <--> K[LLM de IRLab]
```

## 5. Requisitos previos

Para ejecutar el proyecto se necesita:

- Python 3.11.
- Una instancia de Elasticsearch accesible desde la aplicación.
- Las dependencias especificadas en `requirements.txt`.
- Conexión a Internet para instalar las dependencias, realizar nuevas recolecciones o utilizar el servicio LLM.

Opcionalmente:

- Git, para descargar y gestionar el repositorio.
- Docker, para ejecutar Elasticsearch mediante un contenedor.
- Una credencial de acceso al servicio LLM de IRLab, necesaria únicamente para utilizar el asistente de inteligencia artificial.

El buscador tradicional puede utilizarse sin configurar el servicio LLM.

## 6. Instalación y configuración

### 6.1. Obtener el proyecto

Clonar el repositorio sustituyendo `URL_DEL_REPOSITORIO` por su dirección de GitHub, o descargar y descomprimir su contenido. Utilizar la versión integrada del proyecto.

```bash
git clone URL_DEL_REPOSITORIO RIWS
cd RIWS
```

Los siguientes comandos deben ejecutarse desde la carpeta raíz del proyecto, salvo que se indique lo contrario.

### 6.2. Crear un entorno virtual

Se recomienda utilizar un entorno virtual de Python para aislar las dependencias del proyecto.

```bash
python -m venv .venv
```

Activar el entorno según el sistema operativo.

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux y macOS:**

```bash
source .venv/bin/activate
```

En sistemas donde Python 3 se ejecuta mediante el comando `python3`, utilizar dicho comando para crear el entorno virtual.

### 6.3. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
```

El archivo `requirements.txt` contiene las dependencias necesarias y las versiones utilizadas durante el desarrollo del proyecto.

### 6.4. Configurar Elasticsearch

El proyecto requiere una instancia de Elasticsearch en funcionamiento. Se recomienda utilizar la versión 9.5.3, empleada durante el desarrollo.

Si ya se dispone de una instancia compatible accesible en `http://localhost:9200` sin autenticación, no es necesario realizar una nueva instalación. Otras configuraciones requieren adaptar la conexión de la aplicación.

Como alternativa, se puede utilizar Docker:

```bash
docker run -d --name elasticsearch -p 127.0.0.1:9200:9200 -e "discovery.type=single-node" -e "xpack.security.enabled=false" -e "ES_JAVA_OPTS=-Xms1g -Xmx1g" docker.elastic.co/elasticsearch/elasticsearch:9.5.3
```

El nombre del contenedor puede modificarse libremente. Si ya existe un contenedor adecuado y está detenido, iniciarlo con `docker start NOMBRE_DEL_CONTENEDOR` en lugar de crear otro.

Por defecto, el proyecto utiliza Elasticsearch en:

```text
http://localhost:9200
```

Para comprobar que el servicio está disponible:

```bash
curl http://localhost:9200
```

En Windows PowerShell se puede utilizar `curl.exe`. También se puede acceder a dicha dirección desde un navegador web.

**Nota:** la configuración de Docker propuesta está destinada exclusivamente a entornos locales de desarrollo y evaluación, ya que desactiva los mecanismos de seguridad de Elasticsearch.

## 7. Recolección e indexación

### 7.1. Recolección de productos (opcional)

El repositorio incluye los archivos `datos/ldlc.jsonl` y `datos/mediamarkt.jsonl`, por lo que no es necesario repetir la recolección para ejecutar y evaluar el buscador.

Los spiders se encuentran en `recolector/spiders/`. Para consultar los disponibles:

```bash
scrapy list
```

Para realizar una nueva recolección se pueden utilizar los siguientes comandos de Scrapy:

```bash
scrapy crawl ldlc -O datos/ldlc.jsonl
scrapy crawl mediamarkt -O datos/mediamarkt.jsonl
```

**Nota:** estos comandos sobrescriben los archivos existentes. La cantidad de productos obtenidos puede variar según la disponibilidad de las fuentes y la configuración de los spiders. Se recomienda conservar los datos originales para reproducir la evaluación.

### 7.2. Indexación de productos (obligatoria para una instalación nueva)

Con Elasticsearch en funcionamiento, ejecutar desde la raíz del proyecto:

```bash
python indexar.py datos/ldlc.jsonl datos/mediamarkt.jsonl --host http://localhost:9200 --index componentes_v2
```

El índice `componentes_v2` es el que utiliza el buscador.

Para reconstruir completamente el índice, si ya existe:

```bash
python indexar.py datos/ldlc.jsonl datos/mediamarkt.jsonl --host http://localhost:9200 --index componentes_v2 --recreate
```

**Advertencia:** `--recreate` elimina el índice existente y reconstruye su contenido. Utilizar únicamente cuando se desee reemplazarlo.

Para comprobar el número de documentos, abrir en el navegador `http://localhost:9200/componentes_v2/_count` o ejecutar:

```bash
curl http://localhost:9200/componentes_v2/_count
```

En Windows PowerShell también puede utilizarse `curl.exe`. Con el conjunto de datos original se esperan 839 productos en un índice nuevo o reconstruido.

Para consultar las opciones del script:

```bash
python indexar.py --help
```

## 8. Configuración del asistente de inteligencia artificial

Para utilizar el asistente IA es necesario disponer de una credencial válida del servicio LLM de IRLab.

La credencial debe configurarse mediante la variable de entorno `IRLAB_API_KEY`.

**Windows (PowerShell):**

```powershell
$env:IRLAB_API_KEY = "TU_TOKEN"
```

**Linux y macOS:**

```bash
export IRLAB_API_KEY="TU_TOKEN"
```

El archivo `.env.example` documenta la variable de entorno requerida.

La variable debe configurarse en la terminal desde la que se ejecutará la aplicación. El proyecto no carga automáticamente archivos `.env`.

Por motivos de seguridad, las credenciales no deben almacenarse directamente en el código fuente ni incluirse en el repositorio.

Este apartado puede omitirse si únicamente se desea utilizar el buscador tradicional.

## 9. Ejecución de la aplicación

Una vez instaladas las dependencias, iniciado Elasticsearch e indexados los productos, ejecutar:

```bash
python buscador/app.py
```

Acceder a la aplicación desde un navegador web:

```text
http://127.0.0.1:5000/
```

Para detener la aplicación, utilizar `Ctrl + C` en la terminal.

## 10. Utilización del sistema

La interfaz dispone de dos modos de funcionamiento.

### 10.1. Buscador de componentes

Permite realizar búsquedas textuales y aplicar filtros para localizar productos dentro del catálogo.

Ejemplo de búsqueda:

- Consulta: Ryzen.
- Categoría: Procesadores.
- Precio máximo: 300 €.
- Ordenación: Relevancia.

Los resultados muestran la información disponible de cada producto y permiten acceder a la página original de la tienda.

### 10.2. Asistente de inteligencia artificial

Permite obtener recomendaciones personalizadas indicando una necesidad, una categoría de producto y un presupuesto máximo.

Ejemplo:

- Consulta: Busco una tarjeta gráfica para jugar a 1440p con una buena relación calidad-precio.
- Categoría: Tarjetas gráficas.
- Presupuesto máximo: 500 €.

El sistema recupera productos del catálogo y utiliza un LLM para generar una recomendación principal y posibles alternativas, acompañadas de sus respectivas justificaciones.

El proceso puede tardar varios minutos debido al funcionamiento del servicio externo de generación por lotes.

## 11. Funcionamiento del sistema de recomendaciones

El asistente utiliza una estrategia RAG (Retrieval-Augmented Generation), que combina la recuperación de información con la generación de respuestas mediante un modelo de lenguaje.

El proceso consta de las siguientes etapas:

1. Recepción de la consulta, categoría y presupuesto del usuario.
2. Recuperación de productos candidatos mediante Elasticsearch.
3. Recuperación de hasta 100 resultados por categoría y presupuesto, ordenados por precio descendente, y selección de hasta 20 candidatos disponibles en euros según el catálogo.
4. Preparación del contexto que se proporciona al modelo de lenguaje.
5. Envío de la petición al servicio LLM de IRLab mediante su API Batch.
6. Procesamiento de la respuesta y validación de las referencias de los productos.
7. Presentación de las recomendaciones, justificaciones y enlaces originales.

La generación se realiza de forma asíncrona para mantener disponible la interfaz durante el procesamiento de la solicitud.

## 12. API REST

La aplicación proporciona los siguientes endpoints:

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/api/productos` | Búsqueda y filtrado de productos. |
| GET | `/api/categorias` | Consulta de categorías disponibles. |
| GET | `/api/marcas` | Consulta de marcas disponibles. |
| GET | `/api/tiendas` | Consulta de fuentes disponibles. |
| POST | `/api/recomendaciones` | Creación de una solicitud de recomendación. |
| GET | `/api/recomendaciones/<id>` | Consulta del estado y resultado de una recomendación. |

## 13. Estructura del proyecto

```text
RIWS/
├── buscador/
│   ├── app.py
│   ├── static/
│   │   ├── buscador.js
│   │   └── estilos.css
│   └── templates/
│       └── index.html
├── datos/
│   ├── ldlc.jsonl
│   └── mediamarkt.jsonl
├── recolector/
│   ├── spiders/
│   ├── middlewares/
│   ├── items.py
│   ├── pipelines.py
│   └── settings.py
├── LLM/
│   ├── irlab_batch.py
│   ├── preparar_recomendacion.py
│   ├── procesar_recomendacion.py
│   ├── servicio_recomendacion.py
│   ├── pruebas_enriquecimiento/
│   └── pruebas_rag/
├── indexar.py
├── reader.py
├── scrapy.cfg
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

Descripción de los principales componentes:

| Componente | Descripción |
|---|---|
| `recolector/` | Recolección, procesamiento y normalización de productos. |
| `datos/` | Conjunto de datos recolectado. |
| `indexar.py` | Indexación de productos en Elasticsearch. |
| `buscador/` | Aplicación web y API REST. |
| `LLM/` | Integración del modelo de lenguaje y sistema de recomendaciones. |
| `requirements.txt` | Dependencias de Python. |
| `.env.example` | Referencia de las variables de entorno necesarias. |

Durante la ejecución del asistente se genera automáticamente el directorio `LLM/solicitudes/`, excluido del control de versiones.

## 14. Limitaciones

- Los precios y la disponibilidad corresponden al momento de la recolección y pueden variar.
- La calidad de las recomendaciones depende de la información disponible en el catálogo.
- El asistente no verifica automáticamente la compatibilidad ni el rendimiento real de los componentes.
- El modelo de lenguaje puede generar afirmaciones imprecisas.
- La recuperación de candidatos se limita a un subconjunto del catálogo.
- El tiempo de generación depende del servicio externo de IRLab.
- El prototipo admite una solicitud de recomendación simultánea y mantiene su estado en memoria.

Las recomendaciones generadas tienen carácter orientativo y deben contrastarse con las especificaciones originales de los productos.

## 15. Contexto académico

Proyecto desarrollado en el marco de la asignatura Recuperación de Información y Web Semántica del Máster Universitario en Ingeniería Informática de la Universidade da Coruña (UDC).