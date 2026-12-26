/* Ejecuta un tablero del lienzo de diseño (clase DCLogic + plantilla) con Vue 3.
   state / setState / renderVals funcionan como en el lienzo; Vue reusa los nodos, así que las
   transiciones CSS se conservan entre renders.
   El mapa del tablero mide 1312 x 780: va en cajas .mapbox que se escalan para caber en la ventana
   (visor.css), y las cuentas de zoom, arrastre y cortina leen el tamaño de esa caja. */
class DCLogic {
  constructor(props) { this.props = props || {}; this.state = {}; }
  setState() {}
}

function DCRun(Cls, tpl, el) {
  const inst = new Cls({});
  const movil = window.matchMedia("(max-width: 760px)").matches;
  // En celular el panel de capas empieza cerrado en el visor; en los 4 pasos queda abierto.
  if (movil && "panel" in inst.state && !("mode" in inst.state)) inst.state.panel = false;

  const render = Vue.compile(tpl, { cacheHandlers: false, whitespace: "condense" });
  let ventana = null;

  const escalar = () => {
    if (!ventana) return;
    const W = ventana.clientWidth, H = ventana.clientHeight;
    // Escritorio: cabe entero. Celular vertical: se acerca para que la zona llene el ancho y el
    // satélite cubra el alto (se recorre arrastrando).
    const s = Math.min(H / 780, Math.max(Math.min(W / 1312, H / 780), W / 820, H / 1440));
    // Íconos: entre 0,75 y 1,1 de su tamaño de diseño, sin importar la escala del mapa.
    const ico = Math.min(1.1, Math.max(0.75, s));
    ventana.style.setProperty("--s", s.toFixed(4));
    ventana.style.setProperty("--inv", (ico / s).toFixed(4));
  };

  const conectar = () => {
    const v = el.querySelector(".ventana");
    if (!v || v === ventana) return;
    ventana = v;
    const caja = v.querySelector(".mapbox");
    const rect = () => caja.getBoundingClientRect();
    // Lo que el tablero mide con getBoundingClientRect debe ser la caja escalada del mapa.
    v.getBoundingClientRect = rect;
    const capa = v.querySelector('[aria-hidden="true"][style*="touch-action"]');
    if (capa) capa.getBoundingClientRect = rect;
    new ResizeObserver(escalar).observe(v);
    escalar();
  };

  const App = {
    setup() {
      const tick = Vue.ref(0);
      const aplicar = (cambio) => { inst.state = Object.assign({}, inst.state, cambio); tick.value++; };
      const quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      inst.setState = (p) => {
        const cambio = typeof p === "function" ? p(inst.state) : p;
        // Cambio de tema: el navegador funde una foto del antes con el después. Así no anima color por color.
        if ("th" in cambio && document.startViewTransition && !quieto) {
          const raiz = document.documentElement;
          raiz.classList.add("cambia-tema");
          const v = document.startViewTransition(() => { aplicar(cambio); return Vue.nextTick().then(fondo); });
          // Durante el fundido el navegador no entrega los clics a los botones: se corta y se pasa el clic
          const clic = (e) => { if (e.target !== raiz) return; v.skipTransition(); v.finished.then(() => { const b = document.elementFromPoint(e.clientX, e.clientY); if (b) b.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, clientX: e.clientX, clientY: e.clientY })); }); };
          document.addEventListener("click", clic, true);
          const fin = () => { raiz.classList.remove("cambia-tema"); document.removeEventListener("click", clic, true); };
          v.finished.then(fin, fin);
        } else aplicar(cambio);
      };
      const fondo = () => {
        const r = el.firstElementChild;
        if (r) document.documentElement.style.background = getComputedStyle(r).backgroundColor;
      };
      Vue.onMounted(() => { conectar(); fondo(); if (inst.componentDidMount) inst.componentDidMount(); });
      Vue.onUpdated(() => { conectar(); if (inst.componentDidUpdate) inst.componentDidUpdate(); setTimeout(fondo, 520); });
      Vue.onBeforeUnmount(() => { if (inst.componentWillUnmount) inst.componentWillUnmount(); });
      const cache = [];
      return () => { tick.value; return render(inst.renderVals(), cache); };
    },
  };
  Vue.createApp(App).mount(el);
}
