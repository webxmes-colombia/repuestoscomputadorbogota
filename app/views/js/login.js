const form = document.querySelector("#loginForm");
const errorBox = document.querySelector("#loginError");
const button = document.querySelector("#loginButton");

if (localStorage.getItem("accessToken")) location.replace("dashboard.html");

document.querySelector("#togglePassword").addEventListener("click", (event) => {
  const field = document.querySelector("#contrasena");
  const showing = field.type === "text";
  field.type = showing ? "password" : "text";
  event.currentTarget.textContent = showing ? "Ver" : "Ocultar";
  event.currentTarget.setAttribute("aria-label", showing ? "Mostrar contraseña" : "Ocultar contraseña");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  button.disabled = true;
  button.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Validando…';
  try {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        correo: document.querySelector("#correo").value.trim(),
        contrasena: document.querySelector("#contrasena").value,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudo iniciar sesión.");
    localStorage.setItem("accessToken", data.access_token);
    localStorage.setItem("tokenExpiry", String(Date.now() + data.expires_in * 1000));
    location.replace("dashboard.html");
  } catch (error) {
    errorBox.textContent = error.message === "Failed to fetch"
      ? "No se pudo conectar con el servidor. Intenta de nuevo."
      : error.message;
    errorBox.hidden = false;
    button.disabled = false;
    button.innerHTML = 'Iniciar sesión <span aria-hidden="true">→</span>';
  }
});
