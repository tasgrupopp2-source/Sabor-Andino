
(() => {
  // Detecta si el usuario prefiere reducir las animaciones.
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let started = false;

  // Inicia la animación de carga una sola vez.
  function start() {
    if (started) return;
    started = true;

    // Define la duración según la preferencia de movimiento.
    const duration = reduce ? 250 : 3600;
    const t0 = performance.now();
    const bar = document.getElementById('splash-progress');
    const number = document.getElementById('splash-number');

    // Actualiza la barra y el porcentaje de progreso.
    function tick(now) {
      const p = Math.max(0, Math.min(1, (now - t0) / duration));
      bar.style.transform = 'scaleX(' + p + ')';
      number.textContent = Math.round(p * 100) + '%';

      if (p < 1) {
        requestAnimationFrame(tick);
      } else {
        // Oculta la pantalla de carga y redirige al siguiente destino.
        setTimeout(() => {
          document.getElementById('splash').classList.add('exit');
          setTimeout(() => { window.location.href = window.SPLASH_NEXT || '/cuentas/ingresar/'; }, 750);
        }, 400);
      }
    }

    // Ejecuta la animación en el siguiente cuadro.
    requestAnimationFrame(tick);
  }

  // Espera a que la imagen cargue antes de iniciar la animación.
  const art = document.querySelector('.scenic img');
  if (art && art.complete) start();
  else if (art) {
    art.addEventListener('load', start, { once: true });
    art.addEventListener('error', start, { once: true });
    setTimeout(start, 1000);
  } else {
    start();
  }
})();
