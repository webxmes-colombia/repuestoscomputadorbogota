/* metashop: frontend. Habla con la API de FastAPI y pinta el estado. */
const API = "/api";
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const money = (n) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(n);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const texto = (v) => (typeof v === "string" ? v : JSON.stringify(v));

/* Cada visitante tiene su propio objeto Carrito en el servidor, identificado por sid */
let sid = localStorage.getItem("sid");
if (!sid) {
  sid = (crypto.randomUUID && crypto.randomUUID()) || "s" + Math.random().toString(36).slice(2, 14);
  localStorage.setItem("sid", sid);
}

let productos = [];
let carrito = null;
let categoriaActiva = "Todas";
let descendente = false;

/* Color por categoría: el color dice a qué familia pertenece el producto */
const COLORES = [
  { tinte: "#f8e7d9", punto: "#e37e30" },
  { tinte: "#e5efdc", punto: "#72ae46" },
  { tinte: "#e4eaf0", punto: "#31465c" },
  { tinte: "#f5eee5", punto: "#bd5c19" },
  { tinte: "#edf2e8", punto: "#557e37" },
  { tinte: "#e7edf2", punto: "#10243a" },
];
const categorias = () => [...new Set(productos.map((p) => p.categoria))].sort();
const colorCat = (cat) => COLORES[categorias().indexOf(cat) % COLORES.length];

/* ───────── API ───────── */
async function api(ruta, opciones = {}) {
  const res = await fetch(API + ruta, { headers: { "Content-Type": "application/json" }, ...opciones });
  const datos = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detalle = Array.isArray(datos.detail) ? "Revisa los datos del formulario" : datos.detail;
    throw new Error(detalle || "No se pudo completar la acción");
  }
  return datos;
}

function toast(mensaje, tipo = "dark", delay = 3000) {
  const el = document.createElement("div");
  el.className = `toast align-items-center text-bg-${tipo} border-0`;
  el.setAttribute("role", "status");
  el.innerHTML = `<div class="d-flex"><div class="toast-body">${esc(mensaje)}</div>
    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Cerrar"></button></div>`;
  $("#toasts").appendChild(el);
  new bootstrap.Toast(el, { delay }).show();
  el.addEventListener("hidden.bs.toast", () => el.remove());
}

/* ───────── Catálogo ───────── */
async function cargarProductos() {
  const campo = $("#ordenarPor").value;
  const q = new URLSearchParams({ ordenar_por: campo, descendente });
  productos = await api(`/productos?${q}`);
  $("#hintOrden").innerHTML = `Orden aplicado en Python con <code>getattr(producto, '${esc(campo)}')</code>`;
  renderChips();
  renderGrid();
  poblarSelectReflexion();
}

function renderChips() {
  const lista = ["Todas", ...categorias()];
  $("#chips").innerHTML = lista.map((c) => {
    const punto = c === "Todas" ? "" : `<i class="dot" style="background:${colorCat(c).punto}"></i>`;
    return `<button class="chip ${c === categoriaActiva ? "active" : ""}" data-cat="${esc(c)}" aria-pressed="${c === categoriaActiva}">${punto}${esc(c)}</button>`;
  }).join("");
}

function renderGrid() {
  const buscar = $("#buscar").value.trim().toLowerCase();
  const visibles = productos.filter((p) =>
    (categoriaActiva === "Todas" || p.categoria === categoriaActiva) &&
    (!buscar || (p.referencia + " " + p.nombre + " " + p.descripcion + " " + p.ficha + " " + (p.marca || "")).toLowerCase().includes(buscar)));

  if (!visibles.length) {
    $("#grid").innerHTML = `<div class="col-12"><p class="text-muted py-4">Ningún producto coincide con la búsqueda. Prueba con otra palabra o elige otra categoría.</p></div>`;
    return;
  }
  $("#grid").innerHTML = visibles.map((p) => `
    <div class="col">
      <article class="product">
        <button type="button" class="product-visual product-detail-open" style="background:${colorCat(p.categoria).tinte}" data-product-detail="${p.id}" aria-label="Ver detalles de ${esc(p.nombre)}">
          ${p.imagen_url ? `<img src="${esc(p.imagen_url)}" alt="${esc(p.nombre)}" loading="lazy">` : '<span class="product-image-placeholder">Imagen no disponible</span>'}
          <span class="product-cat">${esc(p.categoria)}</span>
        </button>
        <div class="product-body">
          <small class="product-reference">Ref. ${esc(p.referencia)}</small>
          <h3><button type="button" class="product-title-open" data-product-detail="${p.id}">${esc(p.nombre)}</button></h3>
          <p>${esc(p.ficha || p.descripcion)}</p>
          <div class="product-foot">
            <div>
              <div class="price">${money(p.precio)}</div>
              <span class="stock ${p.stock <= 8 ? "low" : ""}">${p.stock} en stock</span>
            </div>
            <button class="btn btn-ink btn-sm" data-add="${p.id}" ${p.stock < 1 ? "disabled" : ""}>
              <i class="bi bi-bag-plus"></i> Agregar
            </button>
          </div>
        </div>
      </article>
    </div>`).join("");
}

function abrirDetalleProducto(productoId) {
  const producto = productos.find((item) => item.id === Number(productoId));
  if (!producto) return;

  $("#detailProductName").textContent = producto.nombre;
  $("#detailProductReference").textContent = `Ref. ${producto.referencia}`;
  $("#detailProductDescription").textContent = producto.descripcion || producto.ficha || "Sin descripción disponible.";
  $("#detailProductPrice").textContent = money(producto.precio);
  $("#detailProductStock").textContent = producto.stock > 0 ? `${producto.stock} unidades disponibles` : "Agotado";
  $("#detailProductStock").classList.toggle("out-of-stock", producto.stock < 1);

  const imagen = $("#detailProductImage");
  imagen.style.backgroundColor = colorCat(producto.categoria).tinte;
  imagen.replaceChildren();
  if (producto.imagen_url) {
    const img = new Image();
    img.src = producto.imagen_url;
    img.alt = producto.nombre;
    imagen.appendChild(img);
  } else {
    const placeholder = document.createElement("span");
    placeholder.textContent = "Imagen no disponible";
    imagen.appendChild(placeholder);
  }

  const detalles = [["Categoría", producto.categoria], ["Tipo", producto.tipo_producto === "portatil" ? "Portátil" : producto.tipo_producto === "teclado" ? "Teclado" : "Producto"]];
  if (producto.marca && producto.tipo_producto !== "portatil") detalles.push(["Marca", producto.marca]);
  if (producto.tipo_producto === "portatil") {
    detalles.push(["Marca", producto.marca || "No especificada"]);
    detalles.push(["Pantalla", producto.pantalla_pulgadas ? `${producto.pantalla_pulgadas} pulgadas` : "No especificada"]);
    detalles.push(["Memoria RAM", producto.ram_gb ? `${producto.ram_gb} GB` : "No especificada"]);
  }
  if (producto.tipo_producto === "teclado") {
    detalles.push(["Instalación", producto.tipo_instalacion === "grapado" ? "Grapado al chasis" : "Sobreponer"]);
    detalles.push(["Retroiluminación", producto.retroiluminacion ? "Sí" : "No"]);
    detalles.push(["Compatibilidad", producto.compatibilidad || "No especificada"]);
  }
  $("#detailProductSpecs").innerHTML = detalles.map(([etiqueta, valor]) =>
    `<div class="detail-spec"><dt>${esc(etiqueta)}</dt><dd>${esc(valor)}</dd></div>`
  ).join("");
  $("#detailAddButton").dataset.add = producto.id;
  $("#detailAddButton").disabled = producto.stock < 1;
  bootstrap.Modal.getOrCreateInstance($("#productDetailModal")).show();
}

/* ───────── Carrito ───────── */
async function cargarCarrito() {
  renderCarrito(await api(`/carrito/${sid}`));
}

function renderCarrito(data) {
  const anterior = carrito ? carrito.unidades : 0;
  carrito = data;

  const badge = $("#cartBadge");
  badge.textContent = data.unidades;
  if (data.unidades !== anterior) {
    badge.classList.remove("bump");
    void badge.offsetWidth;
    badge.classList.add("bump");
  }

  $("#cartItems").innerHTML = data.items.length
    ? data.items.map((i) => `
      <div class="cart-item">
        <div class="ico">${i.imagen_url ? `<img src="${esc(i.imagen_url)}" alt="">` : "Sin imagen"}</div>
        <div class="info">
          <div class="name">${esc(i.nombre)}</div>
          <div class="unit">${money(i.precio)} c/u</div>
          <div class="qty">
            <button data-act="menos" data-id="${i.producto_id}" aria-label="Quitar una unidad de ${esc(i.nombre)}">−</button>
            <span>${i.cantidad}</span>
            <button data-act="mas" data-id="${i.producto_id}" aria-label="Agregar una unidad de ${esc(i.nombre)}">+</button>
          </div>
        </div>
        <div class="text-end">
          <div class="sub">${money(i.subtotal)}</div>
          <button class="btn btn-link btn-sm text-secondary p-0" data-act="quitar" data-id="${i.producto_id}">Quitar</button>
        </div>
      </div>`).join("")
    : `<div class="cart-empty"><span class="big" aria-hidden="true">🛒</span>Tu carrito está vacío. Agrega un producto del catálogo para empezar.</div>`;

  $("#cartSubtotal").textContent = money(data.subtotal);
  $("#cartTotal").textContent = money(data.total);
  $("#rowDescuento").classList.toggle("d-none", !data.descuento_pct);
  $("#descPct").textContent = `(${data.descuento_pct} %)`;
  $("#cartDescuento").textContent = "−" + money(data.descuento_monto);
  $("#btnCheckout").disabled = !data.unidades;
  $("#btnVaciar").classList.toggle("d-none", !data.unidades);

  renderMagicos(data.meta);
}

async function accionCarrito(promesa, mensajeOk) {
  try {
    renderCarrito(await promesa);
    if (mensajeOk) toast(mensajeOk);
  } catch (e) {
    toast(e.message, "danger");
  }
}

const post = (ruta, cuerpo) => api(ruta, { method: "POST", body: JSON.stringify(cuerpo) });

/* ───────── Laboratorio: métodos mágicos (se actualiza con cada cambio del carrito) ───────── */
function terminal(pares) {
  return pares.map(([codigo, resultado]) =>
    `<span class="prompt">&gt;&gt;&gt;</span> <span class="code">${esc(codigo)}</span>\n<span class="result">${esc(texto(resultado))}</span>`
  ).join("\n\n");
}

function renderMagicos(m) {
  const base = [
    ["str(carrito)", m.str],
    ["len(carrito)", m.len],
    ["carrito()", m.call],
  ];
  $("#outHero").innerHTML = terminal(base);
  $("#outMagicos").innerHTML = terminal([
    ["str(carrito)", m.str],
    ["repr(carrito)", m.repr],
    ["len(carrito)", m.len],
    ["carrito()", m.call],
    ["[str(item) for item in carrito]", m.iter],
  ]);
}

/* ───────── Laboratorio: operadores, reflexión, introspección ───────── */
async function cargarOperadores() {
  const datos = await api("/meta/operadores");
  $("#outOperadores").innerHTML = terminal(datos.map((d) => [d.codigo, d.resultado]));
}

async function cargarPolimorfismo() {
  const datos = await api("/meta/polimorfismo");
  $("#outHerencia").innerHTML = terminal([
    ["type(producto).__name__", datos.ejemplos.map((ejemplo) => ejemplo.clase)],
    ["producto.ficha()", datos.ejemplos.map((ejemplo) => ejemplo.resultado)],
  ]);
  $("#textoHerencia").textContent = datos.explicacion;
}

async function cargarAbstraccionPagos() {
  const datos = await api("/meta/pagos");
  $("#outPagos").innerHTML = terminal(datos.ejemplos.map((ejemplo) => [
    `${ejemplo.clase}.${ejemplo.metodo}`,
    ejemplo.resultado,
  ]));
  $("#textoPagos").textContent = datos.explicacion;
}

function poblarSelectReflexion() {
  const sel = $("#refProducto");
  const actual = sel.value;
  sel.innerHTML = productos.map((p) => `<option value="${p.id}">${esc(p.nombre)}</option>`).join("");
  if (actual) sel.value = actual;
}

async function ejecutarReflexion() {
  const id = $("#refProducto").value;
  const atributo = $("#refAtributo").value;
  if (!id) return;
  const datos = await api(`/meta/reflexion/${id}?atributo=${encodeURIComponent(atributo)}`);
  $("#outReflexion").innerHTML = terminal([["p = obtener_producto(" + id + ")", datos.producto], ...datos.pasos.map((p) => [p.codigo, p.resultado])]);
}

async function cargarIntrospeccion() {
  const datos = await api(`/meta/introspeccion?sid=${sid}`);
  $("#outIntrospeccion").innerHTML = datos.clases.map((c, i) => `
    <div class="accordion-item">
      <h3 class="accordion-header">
        <button class="accordion-button ${i ? "collapsed" : ""}" type="button" data-bs-toggle="collapse" data-bs-target="#cls${i}">${esc(c.clase)}</button>
      </h3>
      <div id="cls${i}" class="accordion-collapse collapse ${i ? "" : "show"}" data-bs-parent="#outIntrospeccion">
        <div class="accordion-body">
          <p class="text-secondary">${esc(c.doc)}</p>
          <p><code>__init__${esc(c.init)}</code></p>
          <p class="mb-1">Métodos mágicos</p>
          <div>${c.metodos_magicos.map((m) => `<span class="badge badge-magic">${esc(m)}</span>`).join("")}</div>
          ${Object.keys(c.metodos_publicos).length ? `<p class="mb-1 mt-2">Métodos públicos</p><ul class="ps-3">${Object.entries(c.metodos_publicos).map(([n, s]) => `<li><code>${esc(n)}${esc(s)}</code></li>`).join("")}</ul>` : ""}
          ${c.propiedades.length ? `<p class="mb-1 mt-2">Propiedades</p><ul class="ps-3">${c.propiedades.map((p) => `<li><code>${esc(p)}</code></li>`).join("")}</ul>` : ""}
        </div>
      </div>
    </div>`).join("");

  $("#outObjetos").innerHTML = datos.objetos.map((o) => terminal([
    [`type(${o.nombre}).__name__`, o.tipo],
    [`vars(${o.nombre})`, o.atributos],
    [`hasattr(${o.nombre}, '__iter__')`, o.es_iterable],
    [`hasattr(${o.nombre}, '__len__')`, o.tiene_len],
    [`callable(${o.nombre})`, o.es_callable],
  ])).join("\n\n");
}

/* ───────── Eventos ───────── */
document.addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (chip) { categoriaActiva = chip.dataset.cat; renderChips(); renderGrid(); return; }

  const detalle = e.target.closest("[data-product-detail]");
  if (detalle) { abrirDetalleProducto(detalle.dataset.productDetail); return; }

  const agregar = e.target.closest("[data-add]");
  if (agregar) {
    const nombre = productos.find((p) => p.id == agregar.dataset.add)?.nombre;
    if (agregar.closest("#productDetailModal")) bootstrap.Modal.getInstance($("#productDetailModal"))?.hide();
    accionCarrito(post(`/carrito/${sid}/agregar`, { producto_id: +agregar.dataset.add }), `${nombre} agregado al carrito`);
    return;
  }

  const boton = e.target.closest("[data-act]");
  if (!boton) return;
  const id = +boton.dataset.id;
  if (boton.dataset.act === "mas") accionCarrito(post(`/carrito/${sid}/agregar`, { producto_id: id }));
  if (boton.dataset.act === "menos") accionCarrito(post(`/carrito/${sid}/restar`, { producto_id: id }));
  if (boton.dataset.act === "quitar") accionCarrito(api(`/carrito/${sid}/producto/${id}`, { method: "DELETE" }));
});

$("#buscar").addEventListener("input", renderGrid);
$("#ordenarPor").addEventListener("change", cargarProductos);
$("#btnOrden").addEventListener("click", () => {
  descendente = !descendente;
  $("#btnOrden").innerHTML = `<i class="bi bi-sort-${descendente ? "up" : "down"}"></i>`;
  cargarProductos();
});
$("#btnVaciar").addEventListener("click", () => accionCarrito(api(`/carrito/${sid}`, { method: "DELETE" }), "Carrito vaciado"));
$("#btnReflexion").addEventListener("click", ejecutarReflexion);

$("#btnCheckout").addEventListener("click", () => {
  $("#checkoutTotal").textContent = money(carrito.total);
  bootstrap.Offcanvas.getInstance($("#carritoPanel"))?.hide();
  bootstrap.Modal.getOrCreateInstance($("#checkoutModal")).show();
});

$("#checkoutForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await post(`/carrito/${sid}/checkout`, {
      cliente: $("#cliente").value,
      email: $("#email").value,
      metodo_pago: $("#metodoPago").value,
      tipo_documento: $("#tipoDocumento").value,
      numero_documento: $("#numeroDocumento").value.trim(),
      telefono: $("#telefonoFacturacion").value.trim(),
      direccion: $("#direccionFacturacion").value.trim(),
      ciudad: $("#ciudadFacturacion").value.trim(),
      departamento: $("#departamentoFacturacion").value.trim(),
    });
    bootstrap.Modal.getInstance($("#checkoutModal")).hide();
    e.target.reset();
    toast(`Pedido #${r.pedido_id} · ${r.metodo_pago} · ${r.instrucciones_pago} Factura: ${r.factura.mensaje}`, "success", 10000);
    await Promise.all([cargarCarrito(), cargarProductos()]);
  } catch (err) {
    toast(err.message, "danger");
  }
});

/* Las pestañas del laboratorio cargan sus datos al abrirse */
$('[data-bs-target="#tab-operadores"]').addEventListener("shown.bs.tab", cargarOperadores);
$('[data-bs-target="#tab-herencia"]').addEventListener("shown.bs.tab", cargarPolimorfismo);
$('[data-bs-target="#tab-pagos"]').addEventListener("shown.bs.tab", cargarAbstraccionPagos);
$('[data-bs-target="#tab-reflexion"]').addEventListener("shown.bs.tab", ejecutarReflexion);
$('[data-bs-target="#tab-introspeccion"]').addEventListener("shown.bs.tab", cargarIntrospeccion);

/* ───────── Parallax ───────── */
const capas = $$("[data-speed]");
let pendiente = false;
function parallax() {
  const y = window.scrollY;
  if (y < window.innerHeight * 1.3) {
    capas.forEach((el) => { el.style.transform = `translate3d(0, ${y * el.dataset.speed}px, 0)`; });
  }
  pendiente = false;
}
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  addEventListener("scroll", () => {
    if (!pendiente) { pendiente = true; requestAnimationFrame(parallax); }
  }, { passive: true });
}

/* ───────── Inicio ───────── */
(async function iniciar() {
  try {
    await Promise.all([cargarProductos(), cargarCarrito()]);
  } catch (e) {
    toast("No se pudo conectar con la API. Revisa que los contenedores estén activos.", "danger");
  }
})();
