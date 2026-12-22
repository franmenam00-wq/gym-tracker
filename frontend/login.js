// Este archivo contiene el código JavaScript para manejar la autenticación de usuarios en la aplicación web. 
// Se encarga de enviar las credenciales al servidor, recibir el token de acceso y almacenarlo en el almacenamiento local del navegador.

// Se obtiene el formulario de autenticación y el elemento de mensaje del DOM
const form = document.getElementById("auth-form");
const message = document.getElementById("message");


// Función para obtener las credenciales ingresadas por el usuario en el formulario
function credentials() {
  return {
    username: document.getElementById("username").value,
    password: document.getElementById("password").value,
  };
}


// Función para iniciar sesión enviando las credenciales al servidor y manejando la respuesta
async function login({ username, password }) {
  const body = new URLSearchParams({ username, password });
  const res = await fetch("/token", { method: "POST", body });
  if (!res.ok) throw new Error("Usuario o contraseña incorrectos");
  const data = await res.json();
  localStorage.setItem("token", data.access_token);
  message.style.color = "#86efac";
  message.textContent = "¡Sesión iniciada!";
}


// Función para registrar un nuevo usuario enviando las credenciales al servidor y manejando la respuesta
async function register(creds) {
  const res = await fetch("/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(creds),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "No se pudo crear la cuenta");
  }
  await login(creds);
}

// Se agrega un listener al formulario para manejar el evento de envío, evitando el comportamiento por defecto y llamando a la función de login
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  message.style.color = "#fca5a5";
  try { await login(credentials()); }
  catch (err) { message.textContent = err.message; }
});

// Se agrega un listener al botón de registro para manejar el evento de clic, llamando a la función de registro
document.getElementById("register-btn").addEventListener("click", async () => {
  message.style.color = "#fca5a5";
  try { await register(credentials()); }
  catch (err) { message.textContent = err.message; }
});