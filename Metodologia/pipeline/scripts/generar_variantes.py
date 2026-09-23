# -*- coding: utf-8 -*-
"""
Genera variantes del ejemplo de Random Forest cambiando un parámetro a la vez.

Cada variante es un script independiente en `scripts/variantes/` que, al
ejecutarse, imprime en pantalla Y guarda su salida en
`salidas/experimentos_rf/<nombre>.txt`.

Uso:  python scripts/generar_variantes.py
"""

import json
import re
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
BASE = PIPELINE.parent / "Random Forest" / "ejemplo_random_forest.py"
DESTINO = PIPELINE / "scripts" / "variantes"

# ---------------------------------------------------------------------------
# Las variantes: un cambio a la vez respecto del original.
# Para añadir una nueva, copia una línea y cambia el nombre y el parámetro.
# Parámetros admitidos: N, n_estimators, random_state.
# ---------------------------------------------------------------------------
VARIANTES = {
    "rf_00_original":        {},
    "rf_01_n200":            {"N": 200},
    "rf_02_n5000":           {"N": 5000},
    "rf_03_semilla7":        {"random_state": 7},
    "rf_04_arboles5":        {"n_estimators": 5},
}

# Bloque que se inyecta en cada variante para que guarde su propia salida.
TEE = '''
# --- guardado automático de la salida (añadido por generar_variantes.py) ---
import sys as _sys
from pathlib import Path as _Path

# La consola de Windows usa cp1252 y no sabe escribir las barras "█" del
# PASO 6; sin esto, el script muere con UnicodeEncodeError.
try:
    _sys.__stdout__.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

_salida = _Path(__file__).resolve().parents[2] / "salidas" / "experimentos_rf"
_salida.mkdir(parents=True, exist_ok=True)
_archivo = open(_salida / (_Path(__file__).stem + ".txt"), "w", encoding="utf-8")


class _Tee:
    """Escribe a la consola y al archivo al mismo tiempo."""

    def write(self, texto):
        _sys.__stdout__.write(texto)
        _archivo.write(texto)
        _archivo.flush()

    def flush(self):
        _sys.__stdout__.flush()
        _archivo.flush()


_sys.stdout = _Tee()
# --- fin del bloque de guardado ---
'''


def aplicar_cambios(codigo, cambios):
    """Sustituye los parámetros pedidos en el código fuente del ejemplo."""
    if "N" in cambios:
        codigo = re.sub(r"^N = \d+", f"N = {cambios['N']}", codigo, flags=re.M)

    if "n_estimators" in cambios:
        codigo = re.sub(r"n_estimators=\d+",
                        f"n_estimators={cambios['n_estimators']}", codigo)

    if "random_state" in cambios:
        # Solo el random_state DEL MODELO, no el de train_test_split ni el de rng.
        inicio = codigo.index("RandomForestClassifier(")
        fin = codigo.index(")", inicio)
        bloque = codigo[inicio:fin]
        bloque = re.sub(r"random_state=\d+",
                        f"random_state={cambios['random_state']}", bloque)
        codigo = codigo[:inicio] + bloque + codigo[fin:]

    return codigo


def insertar_tee(codigo):
    """Coloca el bloque de guardado justo después de los imports del ejemplo."""
    ancla = "from sklearn.metrics import"
    corte = codigo.index("\n", codigo.index(ancla)) + 1
    return codigo[:corte] + TEE + codigo[corte:]


def main():
    base = BASE.read_text(encoding="utf-8")
    DESTINO.mkdir(parents=True, exist_ok=True)

    for nombre, cambios in VARIANTES.items():
        codigo = insertar_tee(aplicar_cambios(base, cambios))
        cabecera = (f"# VARIANTE: {nombre}\n"
                    f"# Cambios respecto del original: "
                    f"{cambios if cambios else 'ninguno'}\n"
                    f"# Generado por generar_variantes.py - no editar a mano.\n")
        (DESTINO / f"{nombre}.py").write_text(cabecera + codigo, encoding="utf-8")
        print(f"creado  {nombre}.py   {cambios if cambios else '(original)'}")

    (DESTINO / "variantes.json").write_text(
        json.dumps(VARIANTES, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(VARIANTES)} variantes en {DESTINO}")


if __name__ == "__main__":
    main()
