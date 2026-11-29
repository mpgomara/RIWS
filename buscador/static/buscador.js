
const formulario = document.getElementById("formulario-busqueda");
const listaProductos = document.getElementById("lista-productos");
const totalResultados = document.getElementById("total-resultados");

const botonAnterior = document.getElementById("pagina-anterior");
const botonSiguiente = document.getElementById("pagina-siguiente");
const informacionPagina = document.getElementById("informacion-pagina");
const paginacion = document.getElementById("paginacion");

let paginaActual = 1;
let totalPaginas = 0;
let controladorBusqueda = null;

const productosPorPagina = 20;


// ==========================================
// CARGAR FILTROS
// ==========================================

async function cargarFiltro(endpoint, idSelector, campo) {

    const selector = document.getElementById(idSelector);

    try {
        const respuesta = await fetch(endpoint);

        if (!respuesta.ok) {
            throw new Error("No se pudo cargar el filtro");
        }

        const datos = await respuesta.json();

        datos[campo].forEach((valor) => {

            const opcion = document.createElement("option");

            opcion.value = valor;

            opcion.textContent = campo === "tiendas"
                ? nombreTienda(valor)
                : valor;

            selector.appendChild(opcion);
        });

    } catch (error) {
        console.error(`Error cargando ${campo}:`, error);
    }
}


function nombreTienda(fuente) {

    const tiendas = {
        "ldlc.com": "LDLC",
        "mediamarkt.es": "MediaMarkt"
    };

    return tiendas[fuente] || fuente || "Tienda desconocida";
}


// ==========================================
// FORMATEAR PRECIO
// ==========================================

function formatearPrecio(precio, moneda = "EUR") {

    if (typeof precio !== "number") {
        return "Precio no disponible";
    }

    return precio.toLocaleString("es-ES", {
        style: "currency",
        currency: moneda || "EUR"
    });
}


// ==========================================
// VALIDAR URL EXTERNA
// ==========================================

function urlValida(valor) {

    try {
        const url = new URL(valor);

        if (["http:", "https:"].includes(url.protocol)) {
            return url.href;
        }

    } catch {
        return null;
    }

    return null;
}


// ==========================================
// CREAR ELEMENTO HTML
// ==========================================

function crearElemento(etiqueta, clase, contenido) {

    const elemento = document.createElement(etiqueta);

    if (clase) {
        elemento.className = clase;
    }

    if (contenido !== undefined) {
        elemento.textContent = contenido;
    }

    return elemento;
}


// ==========================================
// CREAR TARJETA DE PRODUCTO
// ==========================================

function crearTarjeta(producto) {

    const tarjeta = crearElemento("article", "producto");

    // Imagen

    const contenedorImagen = crearElemento(
        "div",
        "contenedor-imagen"
    );

    const imagenUrl = urlValida(producto.imagen);

    if (imagenUrl) {

        const imagen = document.createElement("img");

        imagen.src = imagenUrl;
        imagen.alt = producto.titulo || "Componente informático";
        imagen.loading = "lazy";

        imagen.addEventListener("error", () => {
            contenedorImagen.textContent = "Imagen no disponible";
        });

        contenedorImagen.appendChild(imagen);

    } else {
        contenedorImagen.textContent = "Imagen no disponible";
    }

    // Tienda y categoría

    const etiquetas = crearElemento("div", "etiquetas");

    const tienda = crearElemento(
        "span",
        "tienda",
        nombreTienda(producto.fuente)
    );

    if (producto.fuente === "ldlc.com") {
        tienda.classList.add("tienda-ldlc");
    }

    if (producto.fuente === "mediamarkt.es") {
        tienda.classList.add("tienda-mediamarkt");
    }

    const categoria = crearElemento(
        "span",
        "categoria",
        producto.categoria || "Sin categoría"
    );

    etiquetas.append(tienda, categoria);

    // Título

    const nombre = crearElemento(
        "h3",
        "nombre-producto",
        producto.titulo || "Producto sin nombre"
    );

    // Marca

    const marca = crearElemento(
        "span",
        "marca",
        producto.marca || "Marca no disponible"
    );

    // Descripción

    const descripcion = crearElemento(
        "p",
        "descripcion",
        producto.texto || "Sin descripción"
    );

    // Valoración

    const valoracion = crearElemento("div", "valoracion");

    if (
        typeof producto.valoracion === "number"
        && Number.isFinite(producto.valoracion)
    ) {

        const opiniones = producto.num_opiniones;

        valoracion.textContent =
            `★ ${producto.valoracion.toFixed(1)} / 5`;

        if (typeof opiniones === "number") {
            valoracion.textContent += ` (${opiniones} opiniones)`;
        }

    } else {
        valoracion.textContent = "Sin valoraciones";
        valoracion.classList.add("sin-valoracion");
    }

    // Disponibilidad

    const estados = {
        "InStock": "En stock",
        "OutOfStock": "Agotado",
        "PreOrder": "Reserva",
        "BackOrder": "Pendiente de reposición",
        "LimitedAvailability": "Disponibilidad limitada",
        "OnlineOnly": "Disponible online",
        "Discontinued": "Descatalogado"
    };

    const estado = producto.disponibilidad;

    const disponibilidad = crearElemento(
        "span",
        "disponibilidad",
        estados[estado] || "Disponibilidad no confirmada"
    );

    if (estado === "InStock") {
        disponibilidad.classList.add("en-stock");

    } else if (estado === "OutOfStock") {
        disponibilidad.classList.add("sin-stock");
    }

    // Vendedor

    const vendedor = crearElemento(
        "span",
        "vendedor",
        producto.vendedor
            ? `Vendido por: ${producto.vendedor}`
            : "Vendedor no especificado"
    );

    // Precio

    const precio = crearElemento(
        "div",
        "precio",
        formatearPrecio(producto.precio, producto.moneda)
    );

    // Enlace

    const enlaceUrl = urlValida(producto.url);

    const enlace = crearElemento(
        enlaceUrl ? "a" : "span",
        "enlace-producto",
        enlaceUrl ? "Ver en la tienda ↗" : "Enlace no disponible"
    );

    if (enlaceUrl) {
        enlace.href = enlaceUrl;
        enlace.target = "_blank";
        enlace.rel = "noopener noreferrer";
    }

    tarjeta.append(
        contenedorImagen,
        etiquetas,
        nombre,
        marca,
        descripcion,
        valoracion,
        disponibilidad,
        vendedor,
        precio,
        enlace
    );

    return tarjeta;
}


// ==========================================
// BUSCAR PRODUCTOS
// ==========================================

async function buscarProductos(pagina = 1) {

    // Cancelar búsquedas anteriores pendientes

    if (controladorBusqueda) {
        controladorBusqueda.abort();
    }

    const controlador = new AbortController();

    controladorBusqueda = controlador;

    const parametros = new URLSearchParams();

    const campos = {
        q: "consulta",
        categoria: "categoria",
        marca: "marca",
        fuente: "fuente",
        precio_min: "precio-min",
        precio_max: "precio-max",
        orden: "orden"
    };

    Object.entries(campos).forEach(([parametro, id]) => {

        const valor = document.getElementById(id).value.trim();

        if (valor !== "") {
            parametros.set(parametro, valor);
        }
    });

    parametros.set("pagina", pagina);
    parametros.set("limite", productosPorPagina);

    totalResultados.textContent = "Buscando productos...";

    listaProductos.replaceChildren();

    paginacion.hidden = true;

    try {

        const respuesta = await fetch(
            `/api/productos?${parametros}`,
            { signal: controlador.signal }
        );

        const datos = await respuesta.json();

        if (!respuesta.ok) {
            throw new Error(
                datos.error || "No se pudo realizar la búsqueda"
            );
        }

        paginaActual = datos.pagina;
        totalPaginas = datos.total_paginas;

        if (datos.productos.length === 0) {

            totalResultados.textContent =
                "No se encontraron productos con estos filtros.";

            return;
        }

        const inicio =
            (paginaActual - 1) * productosPorPagina + 1;

        const fin =
            inicio + datos.productos.length - 1;

        totalResultados.textContent =
            `${datos.total} productos encontrados. ` +
            `Mostrando ${inicio}–${fin}.`;

        datos.productos.forEach((producto) => {

            listaProductos.appendChild(
                crearTarjeta(producto)
            );
        });

        actualizarPaginacion();

    } catch (error) {

        if (error.name === "AbortError") {
            return;
        }

        console.error(error);

        totalResultados.textContent =
            `Error: ${error.message}`;

        paginacion.hidden = true;
    }
}


// ==========================================
// PAGINACIÓN
// ==========================================

function actualizarPaginacion() {

    paginacion.hidden = totalPaginas <= 1;

    informacionPagina.textContent =
        `Página ${paginaActual} de ${totalPaginas}`;

    botonAnterior.disabled = paginaActual <= 1;

    botonSiguiente.disabled = paginaActual >= totalPaginas;
}


botonAnterior.addEventListener("click", () => {

    if (paginaActual > 1) {

        buscarProductos(paginaActual - 1);

        document.getElementById("resultados")
            .scrollIntoView({ behavior: "smooth" });
    }
});


botonSiguiente.addEventListener("click", () => {

    if (paginaActual < totalPaginas) {

        buscarProductos(paginaActual + 1);

        document.getElementById("resultados")
            .scrollIntoView({ behavior: "smooth" });
    }
});


// ==========================================
// EVENTOS DEL FORMULARIO
// ==========================================

formulario.addEventListener("submit", (evento) => {

    evento.preventDefault();

    buscarProductos(1);
});


document.getElementById("limpiar-filtros")
    .addEventListener("click", () => {

        formulario.reset();

        buscarProductos(1);
    });


document.getElementById("orden")
    .addEventListener("change", () => {

        buscarProductos(1);
    });


// ==========================================
// INICIALIZACIÓN
// ==========================================

async function iniciar() {

    await Promise.all([

        cargarFiltro(
            "/api/categorias",
            "categoria",
            "categorias"
        ),

        cargarFiltro(
            "/api/marcas",
            "marca",
            "marcas"
        ),

        cargarFiltro(
            "/api/tiendas",
            "fuente",
            "tiendas"
        )
    ]);

    buscarProductos(1);
}

iniciar();

// ==========================================
// ASISTENTE DE INTELIGENCIA ARTIFICIAL
// ==========================================

const formularioIA = document.getElementById("formulario-ia");

const botonIA = document.getElementById("generar-recomendacion");

const estadoIA = document.getElementById("estado-ia");

const mensajeIA = document.getElementById("mensaje-ia");

const indicadorIA = document.getElementById("indicador-ia");

const resultadoIA = document.getElementById("resultado-ia");

let recomendacionEnProceso = false;


// ==========================================
// MOSTRAR ESTADO DEL LLM
// ==========================================

function mostrarEstadoIA(mensaje, cargando = true, error = false) {

    document.getElementById("vacio-ia").hidden = true;
    estadoIA.hidden = false;

    mensajeIA.textContent = mensaje;

    indicadorIA.hidden = !cargando;

    estadoIA.classList.toggle("estado-error", error);
}


// ==========================================
// LIMPIAR RECOMENDACIONES ANTERIORES
// ==========================================

function limpiarResultadoIA() {

    const contenedores = [
        "recomendacion-principal",
        "alternativas-ia",
        "conclusion-ia",
        "limitaciones-ia",
        "tokens-ia"
    ];

    contenedores.forEach((id) => {

        document.getElementById(id).replaceChildren();

    });

    resultadoIA.hidden = true;
}


// ==========================================
// CREAR TARJETA DE RECOMENDACIÓN
// ==========================================

function crearTarjetaIA(producto, principal = false) {

    // Reutilizar la tarjeta del buscador tradicional

    const tarjeta = crearTarjeta({

        ...producto,

        categoria: producto.categoria
            || document.getElementById("ia-categoria").value

    });

    tarjeta.classList.add("producto-ia");

    if (principal) {

        tarjeta.classList.add("producto-recomendado");

    }

    const justificacion = crearElemento(
        "div",
        "justificacion-ia"
    );

    const titulo = crearElemento(
        "h4",
        "",
        "¿Por qué se recomienda?"
    );

    const texto = crearElemento(
        "p",
        "",
        producto.justificacion || "Sin justificación disponible."
    );

    justificacion.append(titulo, texto);

    const precio = tarjeta.querySelector(".precio");

    tarjeta.insertBefore(justificacion, precio);

    return tarjeta;
}


// ==========================================
// MOSTRAR RESULTADO DEL LLM
// ==========================================

function mostrarResultadoIA(resultado) {

    limpiarResultadoIA();

    const principal = document.getElementById(
        "recomendacion-principal"
    );

    const alternativas = document.getElementById(
        "alternativas-ia"
    );

    const conclusion = document.getElementById(
        "conclusion-ia"
    );

    const limitaciones = document.getElementById(
        "limitaciones-ia"
    );

    const tokens = document.getElementById("tokens-ia");


    // Recomendación principal

    if (resultado.recomendacion_principal) {

        principal.append(

            crearElemento(
                "h3",
                "titulo-resultado-ia",
                "Recomendación principal"
            ),

            crearTarjetaIA(
                resultado.recomendacion_principal,
                true
            )

        );

    } else {

        principal.appendChild(

            crearElemento(
                "p",
                "texto-secundario",
                "No se ha encontrado una recomendación principal suficientemente justificada."
            )

        );

    }


    // Alternativas

    if (
        Array.isArray(resultado.alternativas)
        && resultado.alternativas.length > 0
    ) {

        alternativas.appendChild(

            crearElemento(
                "h3",
                "titulo-resultado-ia",
                "Otras alternativas"
            )

        );

        const lista = crearElemento(
            "div",
            "lista-alternativas-ia"
        );

        resultado.alternativas.forEach((producto) => {

            lista.appendChild(
                crearTarjetaIA(producto)
            );

        });

        alternativas.appendChild(lista);

    }


    // Conclusión

    if (resultado.conclusion) {

        conclusion.className = "bloque-informacion-ia";

        conclusion.append(

            crearElemento("h3", "", "Conclusión"),

            crearElemento("p", "", resultado.conclusion)

        );

    }


    // Limitaciones

    if (
        Array.isArray(resultado.limitaciones)
        && resultado.limitaciones.length > 0
    ) {

        limitaciones.className = "bloque-informacion-ia";

        limitaciones.appendChild(

            crearElemento(
                "h3",
                "",
                "Limitaciones de la recomendación"
            )

        );

        const lista = document.createElement("ul");

        resultado.limitaciones.forEach((limitacion) => {

            lista.appendChild(

                crearElemento("li", "", limitacion)

            );

        });

        limitaciones.appendChild(lista);

    }


    // Consumo de tokens

    if (resultado.tokens) {

        tokens.textContent =
            `Tokens utilizados: ${resultado.tokens.total}`;

    }

    resultadoIA.hidden = false;
}


// ==========================================
// CONSULTAR ESTADO DE LA SOLICITUD
// ==========================================

async function esperarRecomendacion(solicitudId) {

    const mensajes = {

        pendiente:
            "Solicitud recibida. Preparando recomendación...",

        recuperando_productos:
            "Buscando productos en Elasticsearch...",

        generando_recomendacion:
            "La inteligencia artificial está analizando los productos. Este proceso puede tardar varios minutos...",

        procesando_respuesta:
            "Procesando la recomendación generada..."

    };

    const inicio = Date.now();

    const tiempoMaximo = 15 * 60 * 1000;

    while (Date.now() - inicio < tiempoMaximo) {

        const respuesta = await fetch(
            `/api/recomendaciones/${encodeURIComponent(solicitudId)}`,
            { cache: "no-store" }
        );

        const datos = await respuesta.json();

        if (!respuesta.ok) {

            throw new Error(
                datos.error || "No se pudo consultar la solicitud."
            );

        }

        if (datos.estado === "completado") {

            if (!datos.resultado) {

                throw new Error(
                    "No se recibió el resultado de la recomendación."
                );

            }

            return datos.resultado;

        }

        if (datos.estado === "error") {

            throw new Error(
                datos.error || "Error generando la recomendación."
            );

        }

        mostrarEstadoIA(

            mensajes[datos.estado]
                || "Procesando recomendación..."

        );

        // Esperar tres segundos antes de volver a consultar

        await new Promise((resolve) => {

            setTimeout(resolve, 3000);

        });

    }

    throw new Error(
        "Se ha superado el tiempo de espera. La solicitud podría seguir procesándose en el servidor."
    );
}


// ==========================================
// SOLICITAR RECOMENDACIÓN
// ==========================================

formularioIA.addEventListener("submit", async (evento) => {

    evento.preventDefault();

    if (recomendacionEnProceso) {
        return;
    }

    const consulta = document.getElementById(
        "ia-consulta"
    ).value.trim();

    const categoria = document.getElementById(
        "ia-categoria"
    ).value;

    const presupuesto = Number(
        document.getElementById("ia-presupuesto").value
    );

    if (
        !consulta
        || !categoria
        || !Number.isFinite(presupuesto)
        || presupuesto <= 0
    ) {

        mostrarEstadoIA(
            "Completa correctamente todos los campos.",
            false,
            true
        );

        return;
    }

    recomendacionEnProceso = true;

    botonIA.disabled = true;

    botonIA.textContent = "Generando recomendación...";

    const camposIA = formularioIA.querySelectorAll(
        "input, select, textarea"
    );

    camposIA.forEach((campo) => {
        campo.disabled = true;
    });

    limpiarResultadoIA();

    mostrarEstadoIA("Iniciando solicitud...");

    try {

        const respuesta = await fetch(
            "/api/recomendaciones",
            {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    consulta: consulta,

                    categoria: categoria,

                    presupuesto: presupuesto

                })

            }
        );

        const datos = await respuesta.json();

        if (!respuesta.ok) {

            throw new Error(
                datos.error || "No se pudo iniciar la recomendación."
            );

        }

        const resultado = await esperarRecomendacion(datos.id);

        mostrarResultadoIA(resultado);

        mostrarEstadoIA(
            "Recomendación generada correctamente.",
            false
        );

    } catch (error) {

        console.error("Error del asistente IA:", error);

        mostrarEstadoIA(
            error.message,
            false,
            true
        );

    } finally {

        recomendacionEnProceso = false;

        botonIA.disabled = false;

        botonIA.textContent = "✦ Generar recomendación";

        camposIA.forEach((campo) => {
            campo.disabled = false;
        });

    }

});


// ==========================================
// CARGAR CATEGORÍAS DEL ASISTENTE
// ==========================================

cargarFiltro(
    "/api/categorias",
    "ia-categoria",
    "categorias"
);


// Navegación visual: conserva los formularios y las solicitudes en curso.
const modoNormal = document.getElementById("modo-normal");
const modoIA = document.getElementById("modo-ia");

function cambiarModo(esIA) {
    document.getElementById("panel-normal").hidden = esIA;
    document.getElementById("resultados").hidden = esIA;
    document.getElementById("asistente-ia").hidden = !esIA;
    document.getElementById("resultados-asistente").hidden = !esIA;
    modoNormal.classList.toggle("activo", !esIA);
    modoIA.classList.toggle("activo", esIA);
    modoNormal.setAttribute("aria-pressed", String(!esIA));
    modoIA.setAttribute("aria-pressed", String(esIA));
}

modoNormal.addEventListener("click", () => cambiarModo(false));
modoIA.addEventListener("click", () => cambiarModo(true));
