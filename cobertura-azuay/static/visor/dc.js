/* Ejecuta un tablero del lienzo de diseño (clase DCLogic + plantilla) con Vue 3.
   state / setState / renderVals funcionan como en el lienzo; Vue reusa los nodos, así que las
   transiciones CSS se conservan entre renders. */
class DCLogic {
  constructor(props) { this.props = props || {}; this.state = {}; }
  setState() {}
}

function DCRun(Cls, tpl, el) {
  const inst = new Cls({});
  const render = Vue.compile(tpl, { cacheHandlers: false, whitespace: "condense" });
  const App = {
    setup() {
      const tick = Vue.ref(0);
      inst.setState = (p) => {
        const cambio = typeof p === "function" ? p(inst.state) : p;
        inst.state = Object.assign({}, inst.state, cambio);
        tick.value++;
      };
      const fondo = () => { const r = el.firstElementChild; if (r) document.documentElement.style.background = getComputedStyle(r).backgroundColor; };
      Vue.onMounted(() => { fondo(); if (inst.componentDidMount) inst.componentDidMount(); });
      Vue.onUpdated(() => setTimeout(fondo, 520));
      Vue.onBeforeUnmount(() => { if (inst.componentWillUnmount) inst.componentWillUnmount(); });
      const cache = [];
      return () => { tick.value; return render(inst.renderVals(), cache); };
    },
  };
  Vue.createApp(App).mount(el);

  // El tablero mide 1440 px de ancho: se escala al ancho de la ventana.
  const ajustar = () => {
    const k = Math.min(1, document.documentElement.clientWidth / 1440);
    el.style.transform = k < 1 ? "scale(" + k + ")" : "";
    el.style.marginBottom = k < 1 ? (-(1 - k) * el.offsetHeight) + "px" : "";
    el.style.marginLeft = k < 1 ? "0" : "auto";
    el.style.marginRight = k < 1 ? "0" : "auto";
  };
  window.addEventListener("resize", ajustar);
  requestAnimationFrame(ajustar);
}
