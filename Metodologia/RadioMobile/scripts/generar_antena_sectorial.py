"""Patrón de antena sectorial (.ant) para Radio Mobile.

Las antenas de Claro en El Valle a 700 MHz son paneles Huawei (códigos A236 y A238 del
formulario RNE-2A) con 16–16.4 dBi. El catastro no trae el ancho de haz, así que se usa el
modelo de antena sectorial de 3GPP TR 36.814 (tabla A.2.1.1-2) con los valores típicos de un
panel de 3 sectores:

    horizontal  A_H(φ) = −min(12·(φ/φ3dB)², A_m)     φ3dB = 65°,  A_m = 25 dB
    vertical    A_V(θ) = −min(12·(θ/θ3dB)², SLA_V)   θ3dB = 10°,  SLA_V = 20 dB

El archivo .ant de Radio Mobile es texto con 720 valores en dB relativos al máximo: 360 del
corte horizontal (azimut 0–359°, 0° = dirección de apuntamiento) y 360 del corte vertical
(0° = horizonte). El corte vertical se hace simétrico respecto del horizonte, de modo que no
importa si Radio Mobile cuenta los ángulos hacia arriba o hacia abajo; la inclinación (tilt)
se fija aparte en cada unidad. La ganancia absoluta (16 dBi) va en el sistema, no aquí.

Salida: Metodologia/RadioMobile/antenas/sector65.ant

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\generar_antena_sectorial.py
"""
from pathlib import Path

RADIOMOBILE = Path(__file__).resolve().parents[1]
SALIDA = RADIOMOBILE / "antenas" / "sector65.ant"
PHI_3DB, A_M = 65.0, 25.0
THETA_3DB, SLA_V = 10.0, 20.0


def angulo(k):
    """Ángulo 0–180° respecto de la dirección de máxima radiación."""
    return min(k, 360 - k)


def main():
    SALIDA.parent.mkdir(exist_ok=True)
    horizontal = [-min(12 * (angulo(k) / PHI_3DB) ** 2, A_M) for k in range(360)]
    vertical = [-min(12 * (angulo(k) / THETA_3DB) ** 2, SLA_V) for k in range(360)]
    SALIDA.write_text("\n".join(f"{min(g, 0.0) if g < -0.005 else 0.0:.2f}" for g in horizontal + vertical) + "\n", encoding="ascii")
    print(f"{SALIDA.name}: 720 valores; −3 dB en ±{PHI_3DB / 2:.1f}° (H) y ±{THETA_3DB / 2:.1f}° (V)")


if __name__ == "__main__":
    main()
