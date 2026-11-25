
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
