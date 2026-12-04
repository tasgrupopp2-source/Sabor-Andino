
(() => {
  // Obtiene los elementos principales de la interfaz.
  const scenes = [...document.querySelectorAll('.scene')];
  const dots = [...document.querySelectorAll('.dot')];
  const pass = document.getElementById('pass');
  const toggle = document.getElementById('toggle');

  // Detecta si el usuario prefiere reducir las animaciones.
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let current = 0, timer;

  // Cambia la escena activa y su indicador.
  function go(i) {
    scenes[current].classList.remove('active');
    dots[current].classList.remove('active');
    current = i;
    scenes[current].classList.add('active');
    dots[current].classList.add('active');
  }

  // Avanza automáticamente entre las escenas cada 5 segundos.
  function next() {
    go((current + 1) % scenes.length);
    timer = setTimeout(next, 5000);
  }

  // Permite cambiar de escena haciendo clic en los indicadores.
  dots.forEach((d, i) => d.addEventListener('click', () => {
    clearTimeout(timer);
    go(i);
    timer = setTimeout(next, 5000);
  }));

  // Inicia la reproducción automática si hay más de una escena.
  if (!reduce && scenes.length > 1) {
    timer = setTimeout(next, 5000);
  }

  // Permite mostrar u ocultar la contraseña.
  toggle.addEventListener('click', () => {
    const show = pass.type === 'password';
    pass.type = show ? 'text' : 'password';
    toggle.setAttribute('aria-label', show ? 'Ocultar contraseña' : 'Mostrar contraseña');
    document.getElementById('eye-line').setAttribute('visibility', show ? 'visible' : 'hidden');
  });

  // Evita el envío real del formulario y muestra un mensaje de demostración.
  document.getElementById('access').addEventListener('submit', e => {
    e.preventDefault();
    const alert = document.getElementById('alert');
    if (alert) {
      alert.hidden = false;
      alert.querySelector('p').textContent = 'Interfaz de demostración. La autenticación aún no está conectada.';
    }
  });
})();
