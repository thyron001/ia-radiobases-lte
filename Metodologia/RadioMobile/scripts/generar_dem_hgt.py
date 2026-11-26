"""Teselas .hgt (formato SRTM de 1") a partir del DEM Copernicus GLO-30, para Radio Mobile.

Radio Mobile lee el relieve en formato SRTM: teselas de 1°×1° en WGS84 con 3601×3601 nodos
(enteros de 16 bits, big-endian), donde la primera fila es el borde norte y la primera columna
el borde oeste. El DEM de la tesis (Topografia Periurbana/dem_periurbanas_utm17s_30m.tif) ya está
llevado a UTM 17S, así que aquí se parte de las teselas originales de Copernicus GLO-30 (las
mismas cuatro, S03/S04 × W079/W080, del bucket público de AWS) para no remuestrear dos veces.

Copernicus da 3600×3600 píxeles por tesela (valor de área, centro del píxel a medio segundo
del borde). Un nodo .hgt cae justo en la esquina común de cuatro píxeles, así que su valor es
el promedio de esos cuatro (interpolación bilineal exacta). En los bordes exteriores del mosaico
se repite la última fila o columna; esos bordes quedan a más de 100 km de El Valle.

Salida: Metodologia/RadioMobile/dem/S03W079.hgt, S03W080.hgt, S04W079.hgt, S04W080.hgt

Uso (desde la raíz del repositorio):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\generar_dem_hgt.py
"""
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge

RADIOMOBILE = Path(__file__).resolve().parents[1]
SALIDA = RADIOMOBILE / "dem"
COPERNICUS = ("/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/"
              "Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM/Copernicus_DSM_COG_10_{lat}_00_{lon}_00_DEM.tif")
# Esquina suroeste de cada tesela (lat, lon), como en el nombre SRTM.
TESELAS = [(-3, -79), (-3, -80), (-4, -79), (-4, -80)]
N = 3600  # píxeles Copernicus por grado


def nombre(lat, lon):
    return f"{'S' if lat < 0 else 'N'}{abs(lat):02d}", f"{'W' if lon < 0 else 'E'}{abs(lon):03d}"


def main():
    SALIDA.mkdir(exist_ok=True)
    sur = min(t[0] for t in TESELAS)
    norte = max(t[0] for t in TESELAS) + 1
    oeste = min(t[1] for t in TESELAS)
    este = max(t[1] for t in TESELAS) + 1

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
        fuentes = [rasterio.open(COPERNICUS.format(lat=a, lon=o)) for a, o in (nombre(*t) for t in TESELAS)]
        for f in fuentes:
            assert f.width == N and f.height == N, f"{f.name}: {f.width}×{f.height}, se esperaba {N}×{N}"
        mosaico, transform = merge(fuentes, bounds=(oeste, sur, este, norte), res=1 / N)
        for f in fuentes:
            f.close()
    z = mosaico[0].astype("float64")
    alto, ancho = z.shape
    assert (alto, ancho) == ((norte - sur) * N, (este - oeste) * N), z.shape
    print(f"Mosaico Copernicus {ancho}×{alto}, elevación {z.min():.0f}–{z.max():.0f} m")

    # Nodos en las esquinas de los píxeles: promedio de los 4 píxeles vecinos (borde repetido).
    p = np.pad(z, 1, mode="edge")
    nodos = (p[:-1, :-1] + p[:-1, 1:] + p[1:, :-1] + p[1:, 1:]) / 4.0  # (alto+1)×(ancho+1)

    for lat, lon in TESELAS:
        fila0 = (norte - (lat + 1)) * N  # fila del borde norte de la tesela
        col0 = (lon - oeste) * N
        bloque = nodos[fila0:fila0 + N + 1, col0:col0 + N + 1]
        assert bloque.shape == (N + 1, N + 1)
        a, o = nombre(lat, lon)
        ruta = SALIDA / f"{a}{o}.hgt"
        np.round(bloque).astype(">i2").tofile(ruta)
        print(f"  {ruta.name}: {bloque.min():.0f}–{bloque.max():.0f} m")


if __name__ == "__main__":
    main()
