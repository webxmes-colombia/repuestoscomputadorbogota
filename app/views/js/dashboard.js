const token = localStorage.getItem("accessToken");
const expiry = Number(localStorage.getItem("tokenExpiry") || 0);
const money = (value) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(value);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
let productosDashboard = [];

function cerrarSesion() {
  localStorage.removeItem("accessToken");
  localStorage.removeItem("tokenExpiry");
  location.replace("login.html");
}

document.querySelector("#logoutButton").addEventListener("click", cerrarSesion);

async function iniciarDashboard() {
  if (!token || (expiry && Date.now() >= expiry)) return cerrarSesion();
  try {
    const response = await fetch("/api/dashboard/resumen", {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await response.json();
    if (response.status === 401) return cerrarSesion();
    if (!response.ok) throw new Error(data.detail || "No se pudo cargar el panel.");

    const nombre = data.usuario.nombre.trim().split(/\s+/)[0];
    document.querySelector("#userName").textContent = data.usuario.nombre;
    document.querySelector("#welcomeName").textContent = nombre;
    document.querySelector("#userRole").textContent = data.usuario.rol;
    document.querySelector("#userAvatar").textContent = nombre.charAt(0).toUpperCase();
    document.querySelector("#metricProducts").textContent = data.inventario.productos;
    document.querySelector("#metricUnits").textContent = Number(data.inventario.unidades).toLocaleString("es-CO");
    document.querySelector("#metricLow").textContent = data.inventario.stock_bajo;
    document.querySelector("#metricOrders").textContent = data.ventas.pedidos;
    document.querySelector("#metricSales").textContent = `Ventas acumuladas: ${money(data.ventas.total)}`;

    const rows = data.pedidos_recientes.map((pedido) => `
      <tr>
        <td><span class="order-id">#${pedido.id}</span></td>
        <td class="customer-name">${esc(pedido.cliente)}</td>
        <td class="customer-email">${esc(pedido.email)}</td>
        <td>${new Intl.DateTimeFormat("es-CO", { dateStyle: "medium", timeStyle: "short" }).format(new Date(pedido.creado_en))}</td>
        <td>${pedido.metodo_pago === "daviplata" ? "Daviplata" : "Nequi"}</td>
        <td class="text-end order-total">${money(pedido.total)}</td>
      </tr>`).join("");
    document.querySelector("#ordersBody").innerHTML = rows || '<tr><td colspan="6" class="table-state">Aún no hay pedidos registrados.</td></tr>';
    await cargarProductos();
  } catch (error) {
    const box = document.querySelector("#dashError");
    box.textContent = error.message;
    box.hidden = false;
    document.querySelector("#ordersBody").innerHTML = '<tr><td colspan="6" class="table-state">No se pudieron cargar los datos.</td></tr>';
  }
}

iniciarDashboard();

async function pedirConSesion(url, options = {}) {
  const bodyEsFormulario = options.body instanceof FormData;
  const response = await fetch(url, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(options.body && !bodyEsFormulario ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  const data = response.status === 204 ? null : await response.json();
  if (response.status === 401) return cerrarSesion();
  if (!response.ok) throw new Error(data?.detail || "No se pudo completar la operación.");
  return data;
}

async function cargarProductos() {
  try {
    productosDashboard = await pedirConSesion("/api/dashboard/productos");
    renderProductos();
  } catch (error) {
    document.querySelector("#productsBody").innerHTML = `<tr><td colspan="6" class="table-state">${esc(error.message)}</td></tr>`;
  }
}

function renderProductos() {
  const body = document.querySelector("#productsBody");
  if (!productosDashboard.length) {
    body.innerHTML = '<tr><td colspan="6" class="table-state">Aún no hay productos activos.</td></tr>';
    return;
  }
  body.innerHTML = productosDashboard.map((producto) => `
    <tr>
      <td><span class="sku-pill">${esc(producto.referencia)}</span></td>
      <td><div class="product-cell">${producto.imagen_url ? `<img class="product-thumb" src="${esc(producto.imagen_url)}" alt="" loading="lazy">` : '<span class="product-thumb-empty">Sin imagen</span>'}<span><strong>${esc(producto.nombre)}</strong><small>${esc(producto.ficha || producto.descripcion)}</small>${producto.comentarios ? `<small class="product-comment">${esc(producto.comentarios)}</small>` : ""}</span></div></td>
      <td>${esc(producto.categoria)}${producto.tipo_producto === "portatil" ? '<small class="type-label">Portátil</small>' : producto.tipo_producto === "teclado" ? '<small class="type-label">Teclado</small>' : ""}</td>
      <td class="order-total">${money(producto.precio)}</td>
      <td><span class="stock-pill ${producto.stock <= 8 ? "low" : ""}">${producto.stock}</span></td>
      <td><div class="product-actions"><button class="product-action" type="button" data-edit-product="${producto.id}" aria-label="Editar ${esc(producto.nombre)}" title="Editar"><i class="bi bi-pencil"></i></button><button class="product-action delete" type="button" data-delete-product="${producto.id}" aria-label="Desactivar ${esc(producto.nombre)}" title="Desactivar"><i class="bi bi-trash3"></i></button></div></td>
    </tr>`).join("");
}

const dialog = document.querySelector("#productDialog");
const productForm = document.querySelector("#productForm");
const formError = document.querySelector("#productFormError");

function mensajeProducto(texto, error = false) {
  const box = document.querySelector("#productMessage");
  box.textContent = texto;
  box.classList.toggle("error", error);
  box.hidden = false;
  window.setTimeout(() => { box.hidden = true; }, 4500);
}

function abrirFormulario(producto = null) {
  productForm.reset();
  formError.hidden = true;
  document.querySelector("#productId").value = producto?.id || "";
  document.querySelector("#productDialogTitle").textContent = producto ? "Editar producto" : "Nuevo producto";
  document.querySelector("#saveProductButton").textContent = producto ? "Guardar cambios" : "Guardar producto";
  document.querySelector("#productName").value = producto?.nombre || "";
  document.querySelector("#productCategory").value = producto?.categoria || "";
  document.querySelector("#productReference").value = producto?.referencia || "";
  document.querySelector("#productType").value = producto?.tipo_producto || "producto";
  document.querySelector("#productImageUrl").value = producto?.imagen_url || "";
  document.querySelector("#productBrand").value = producto?.marca || "";
  document.querySelector("#productScreen").value = producto?.pantalla_pulgadas ?? "";
  document.querySelector("#productRam").value = producto?.ram_gb ?? "";
  document.querySelector("#productMounting").value = producto?.tipo_instalacion || "sobreponer";
  document.querySelector("#productBacklight").value = producto?.retroiluminacion ? "true" : "false";
  document.querySelector("#productCompatibility").value = producto?.compatibilidad || "";
  document.querySelector("#productPrice").value = producto?.precio ?? "";
  document.querySelector("#productStock").value = producto?.stock ?? "";
  document.querySelector("#productDescription").value = producto?.descripcion || "";
  document.querySelector("#productComments").value = producto?.comentarios || "";
  mostrarImagen(producto?.imagen_url || "");
  actualizarCamposTipo();
  dialog.showModal();
}

function mostrarImagen(url) {
  const preview = document.querySelector("#productImagePreview");
  preview.replaceChildren();
  if (url && url.startsWith("/uploads/products/")) {
    const image = new Image();
    image.src = url;
    image.alt = "Vista previa de la imagen del producto";
    preview.appendChild(image);
  } else {
    preview.textContent = "Selecciona una imagen para verla aquí";
  }
}

document.querySelector("#productImage").addEventListener("change", (event) => {
  const file = event.currentTarget.files[0];
  if (!file) {
    mostrarImagen(document.querySelector("#productImageUrl").value);
    return;
  }
  const extension = file.name.split(".").pop().toLowerCase();
  const allowed = ["jpg", "jpeg", "png", "webp"];
  if (!allowed.includes(extension) || file.size > 5 * 1024 * 1024) {
    event.currentTarget.value = "";
    formError.textContent = "Elige una imagen JPG, PNG o WebP de máximo 5 MB.";
    formError.hidden = false;
    mostrarImagen(document.querySelector("#productImageUrl").value);
    return;
  }
  formError.hidden = true;
  const preview = document.querySelector("#productImagePreview");
  preview.replaceChildren();
  const image = new Image();
  image.src = URL.createObjectURL(file);
  image.alt = "Vista previa de la imagen seleccionada";
  preview.appendChild(image);
});

function actualizarCamposTipo() {
  const esPortatil = document.querySelector("#productType").value === "portatil";
  document.querySelector("#productBrand").required = esPortatil;
  document.querySelectorAll(".laptop-field").forEach((campo) => {
    campo.hidden = !esPortatil;
    const input = campo.querySelector("input");
    input.required = esPortatil;
  });
  const esTeclado = document.querySelector("#productType").value === "teclado";
  document.querySelectorAll(".keyboard-field").forEach((campo) => {
    campo.hidden = !esTeclado;
    const input = campo.querySelector("input, select");
    input.required = esTeclado;
  });
}

document.querySelector("#newProductButton").addEventListener("click", () => abrirFormulario());
document.querySelector("#productType").addEventListener("change", actualizarCamposTipo);
document.querySelector("#closeProductDialog").addEventListener("click", () => dialog.close());
document.querySelector("#cancelProductDialog").addEventListener("click", () => dialog.close());

document.querySelector("#productsBody").addEventListener("click", async (event) => {
  const editButton = event.target.closest("[data-edit-product]");
  if (editButton) {
    const producto = productosDashboard.find((item) => item.id === Number(editButton.dataset.editProduct));
    if (producto) abrirFormulario(producto);
    return;
  }
  const deleteButton = event.target.closest("[data-delete-product]");
  if (!deleteButton) return;
  const id = Number(deleteButton.dataset.deleteProduct);
  const producto = productosDashboard.find((item) => item.id === id);
  if (!producto || !confirm(`¿Desactivar «${producto.nombre}»? Dejará de aparecer en la tienda.`)) return;
  try {
    await pedirConSesion(`/api/dashboard/productos/${id}`, { method: "DELETE" });
    await Promise.all([cargarProductos(), iniciarResumen()]);
    mensajeProducto("Producto desactivado; ya no aparece en la tienda.");
  } catch (error) {
    mensajeProducto(error.message, true);
  }
});

productForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.hidden = true;
  const id = document.querySelector("#productId").value;
  const payload = {
    referencia: document.querySelector("#productReference").value.trim(),
    nombre: document.querySelector("#productName").value.trim(),
    categoria: document.querySelector("#productCategory").value.trim(),
    descripcion: document.querySelector("#productDescription").value.trim(),
    comentarios: document.querySelector("#productComments").value.trim(),
    precio: Number(document.querySelector("#productPrice").value),
    stock: Number(document.querySelector("#productStock").value),
    imagen_url: document.querySelector("#productImageUrl").value,
    tipo_producto: document.querySelector("#productType").value,
    marca: document.querySelector("#productBrand").value.trim() || null,
    pantalla_pulgadas: Number(document.querySelector("#productScreen").value) || null,
    ram_gb: Number(document.querySelector("#productRam").value) || null,
    tipo_instalacion: document.querySelector("#productType").value === "teclado" ? document.querySelector("#productMounting").value : null,
    retroiluminacion: document.querySelector("#productType").value === "teclado" ? document.querySelector("#productBacklight").value === "true" : null,
    compatibilidad: document.querySelector("#productType").value === "teclado" ? document.querySelector("#productCompatibility").value.trim() : null,
  };
  if (payload.tipo_producto === "teclado") {
    const datosTeclado = [
      [payload.tipo_instalacion, "Selecciona grapado al chasis o sobreponer.", "#productMounting"],
      [payload.retroiluminacion, "Indica si tiene retroiluminación.", "#productBacklight"],
      [payload.compatibilidad, "Escribe al menos un equipo o modelo compatible.", "#productCompatibility"],
    ];
    const faltante = datosTeclado.find(([valor]) => valor === null || valor === undefined || valor === "");
    if (faltante) {
      formError.textContent = faltante[1];
      formError.hidden = false;
      document.querySelector(faltante[2]).focus();
      return;
    }
  }
  const saveButton = document.querySelector("#saveProductButton");
  saveButton.disabled = true;
  try {
    const imageFile = document.querySelector("#productImage").files[0];
    if (imageFile) {
      const form = new FormData();
      form.append("file", imageFile);
      form.append("categoria", payload.categoria);
      form.append("marca", payload.marca || "");
      form.append("nombre", payload.nombre);
      const imageData = await pedirConSesion("/api/dashboard/images/product", { method: "POST", body: form });
      payload.imagen_url = imageData.imagen_url;
    }
    if (!payload.imagen_url) throw new Error("Agrega una imagen JPG, PNG o WebP para este producto.");
    await pedirConSesion(id ? `/api/dashboard/productos/${id}` : "/api/dashboard/productos", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    dialog.close();
    await Promise.all([cargarProductos(), iniciarResumen()]);
    mensajeProducto(id ? "Cambios guardados." : "Producto creado.");
  } catch (error) {
    formError.textContent = error.message;
    formError.hidden = false;
  } finally {
    saveButton.disabled = false;
    saveButton.textContent = id ? "Guardar cambios" : "Guardar producto";
  }
});

async function iniciarResumen() {
  try {
    const data = await pedirConSesion("/api/dashboard/resumen");
    document.querySelector("#metricProducts").textContent = data.inventario.productos;
    document.querySelector("#metricUnits").textContent = Number(data.inventario.unidades).toLocaleString("es-CO");
    document.querySelector("#metricLow").textContent = data.inventario.stock_bajo;
  } catch (error) {
    const box = document.querySelector("#dashError");
    box.textContent = error.message;
    box.hidden = false;
  }
}
