"""Grilla común: los 10 000 puntos en que se evalúan todas las operadoras, herramientas y escenarios.

Son los puntos de la cobertura cartesiana de Radio Mobile sobre el mapa de El Valle (centro −2.946014, −78.968315;
500 × 500 píxeles, 15 km; tamaño del dibujo 5). Esa grilla depende solo del mapa y del tamaño del dibujo, no de la red ni
de la frecuencia, así que se toman las coordenadas de una cobertura ya exportada sobre ese mapa
(Metodologia/RadioMobile/escenario_A_actual/cobertura_A.txt; solo lat y lon).

Salida: datos/grilla.csv

Uso (desde la raíz del repositorio; solo hace falta si se borra la grilla):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe "Analisis de Resultados\\scripts\\crear_grilla.py"
"""
from comun import GRILLA, METODOLOGIA, leer_rm

GRILLA_RM = METODOLOGIA / "RadioMobile" / "escenario_A_actual" / "cobertura_A.txt"


def main():
    g = leer_rm(GRILLA_RM)[["lat", "lon"]]
    GRILLA.parent.mkdir(parents=True, exist_ok=True)
    g.to_csv(GRILLA, index=False, encoding="utf-8")
    print(f"Grilla: {len(g)} puntos → {GRILLA}")


if __name__ == "__main__":
    main()
