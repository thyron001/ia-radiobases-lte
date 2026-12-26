"""Colores de los niveles de cobertura: tres tonos por operadora, para las imágenes (prep_sat4) y la leyenda (gen_pasos).

Como programa, vuelve a pintar las imágenes de static/visor/ con estos colores:
    python tools/visor/generadores/paleta.py
La opacidad casi igual de cada nivel (baja < media < alta) sirve para reconocerlo al volver a pintar.
"""
#                 baja       media      alta
NIVELES = {
    "claro": ("#FFC9A3", "#FF5A3D", "#A3001B"),
    "tigo": ("#D3F2A0", "#3CBF62", "#00623A"),
    "cnt": ("#B9E3FF", "#3D9BFF", "#0B3FA8"),
    "todas": ("#C9F5F2", "#2FC4D6", "#0B6C93"),
}
OPACIDAD = (222, 225, 228)
ARCHIVOS = {"claro": ("cobertura_claro", "cobertura_prop_claro"), "tigo": ("cobertura_movistar", "cobertura_prop_tigo"),
            "cnt": ("cobertura_cnt", "cobertura_prop_cnt"), "todas": ("cobertura_todas", "cobertura_prop_todas")}


def pintar(niveles, op):
    """Matriz de niveles (0 sin, 1 baja, 2 media, 3 alta) -> imagen RGBA."""
    import numpy as np
    from PIL import Image
    t = np.zeros((4, 4), np.uint8)
    for i, (c, a) in enumerate(zip(NIVELES[op], OPACIDAD), 1):
        t[i] = [int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), a]
    return Image.fromarray(t[niveles], "RGBA")


def main():
    from pathlib import Path
    import numpy as np
    from PIL import Image
    est = Path(__file__).resolve().parents[3] / "static/visor"
    for op, fs in ARCHIVOS.items():
        for f in fs:
            a = np.array(Image.open(est / f"{f}.png").convert("RGBA"))[..., 3]
            v = np.unique(a)
            assert len(v) == 4 and v[0] == 0, (f, v)
            n = np.searchsorted(v, a)
            im = pintar(n, op)
            im.save(est / f"{f}.png", optimize=True)
            im.save(est / f"{f}.webp", lossless=True, method=6)
            assert (np.searchsorted(v, a) == np.searchsorted((0, *OPACIDAD), np.array(Image.open(est / f"{f}.webp").convert("RGBA"))[..., 3])).all()
            print(f, [round(100 * (n == i).mean(), 1) for i in (1, 2, 3)])


if __name__ == "__main__":
    main()
