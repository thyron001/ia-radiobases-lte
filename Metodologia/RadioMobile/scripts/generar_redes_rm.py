"""Archivos de red de Radio Mobile (.net) para el Escenario A y los tres Escenarios B.

El .net es binario y no tiene documentación pública. Se parte de una plantilla guardada por
Radio Mobile (plantilla/plantilla.net, versión 4000) y se reescriben solo los campos cuyo lugar
se descifró comparando Prueba1/default.net con referencia/referencia.net (la misma red con la
antena de un sistema cambiada a sector65.ant y una unidad apuntada a 123° con −4° de elevación).

La plantilla es la red A tal como la guardó Radio Mobile con el mapa de El Valle abierto. La
primera versión usaba Prueba1/default.net con las dos rutas de imagen vaciadas, y Radio Mobile
la leyó mal desde las rutas en adelante (antenas omni y azimuts en 0°): el bloque que sigue a
las rutas cambia de largo según cuáles estén llenas. Por eso ahora se respeta el patrón de
rutas llenas o vacías de la plantilla y las secciones finales se ubican desde el final.

    0        float32   versión (4000)
    4        int16 ×3  n_redes (25), n_unidades (50), n_sistemas (25)
    10       unidades  50 × 44 B: lon, lat, cota (float32), 12 B de estado, nombre (20 car.)
    2210     sistemas  25 × 50 B: potencia W, umbral dBm, pérdida línea dB, ganancia dBi,
                       altura m (float32), nombre (30 car.)
    3460     rol       50 × 25 B [unidad][red]: 0x80 = miembro, bits bajos = rol (0 mando)
    4710     sistema   50 × 25 int16 [unidad][red], índice de sistema desde 1
    7210     redes     25 × 72 B: f mín, f máx (MHz, float32), polarización (int16),
                       permitividad, conductividad, refractividad (float32), clima (int16),
                       modo, %tiempo, %ubicaciones, %situaciones, ..., nombre (30 car.)
    9010     74 B de opciones (se copian), luego 3 rutas (int16 largo + texto): mapa e
             imágenes
    ...      bloque de largo variable (se copia) hasta el contador de sistemas (int16 = 25) y 25 nombres
             de antena (int16 largo + texto; vacío = omnidireccional)
    ...      azimut   50 × 25 int16 [unidad][red], décimas de grado
    ...      int16 50 + 50 int16 (se copian)
    ...      int16 25, int16 50, elevación 50 × 25 int16 [unidad][red], décimas de grado
    ...      resto (versión y ruta de landheight.dat), se copia

Parámetros de la red (README.md): banda 28 (758–803 MHz), clima continental templado,
potencia por subportadora para que la señal calculada sea RSRP, umbral −140 dBm.

Uso (desde la raíz del repositorio, después de definir_escenarios.py):
    Metodologia\\pipeline\\.venv\\Scripts\\python.exe Metodologia\\RadioMobile\\scripts\\generar_redes_rm.py
"""
import math
import struct
from pathlib import Path

import pandas as pd

from definir_escenarios import cota

RADIOMOBILE = Path(__file__).resolve().parents[1]
PLANTILLA = RADIOMOBILE / "plantilla" / "plantilla.net"
MAPA = RADIOMOBILE / "mapa" / "ElValle.map"
IMAGEN_MAPA = RADIOMOBILE / "mapa" / "ElValle.bmp"
ANTENA = "sector65.ant"

N_REDES, N_UNIDADES, N_SISTEMAS = 25, 50, 25
OFF_UNIDADES, LARGO_UNIDAD = 10, 44
OFF_SISTEMAS, LARGO_SISTEMA = 2210, 50
OFF_ROL, OFF_SISTEMA_UR, OFF_REDES, LARGO_RED = 3460, 4710, 7210, 72
OFF_RUTAS = 9084

# Red y receptor (ver README.md).
F_MIN, F_MAX = 758.0, 803.0
CLIMA_CONTINENTAL_TEMPLADO = 5
SUBPORTADORAS = 600  # 10 MHz
UMBRAL_DBM = -140.0
PERDIDA_LINEA_DB = 0.5
RECEPTOR = {"nombre": "Telefono 1.5 m", "potencia_w": 0.1, "umbral": UMBRAL_DBM,
            "perdida": 0.0, "ganancia": 0.0, "altura": 1.5, "antena": ""}
# Unidad móvil: la cobertura cartesiana combinada pide una unidad móvil de la red y usa su
# sistema (el receptor). Su posición no influye en el cálculo; se pone en el centro del mapa.
MOVIL = {"unidad": "Movil", "lat": -2.946014, "lon": -78.968315, "azimut_deg": 0.0}

ESCENARIOS = {
    "escenario_A_actual/unidades_A.csv": ("escenario_A_actual/ElValle_A.net", "Claro 700 - A actual"),
    "RM_sesion2_modelo_final_S16/escenario_B/unidades_B.csv":
        ("RM_sesion2_modelo_final_S16/escenario_B/ElValle_B_sesion2.net", "Claro 700 - B sesion 2"),
    "RM_sesion3_fuera_de_bloque/escenario_B/unidades_B.csv":
        ("RM_sesion3_fuera_de_bloque/escenario_B/ElValle_B_sesion3.net", "Claro 700 - B sesion 3"),
    "RM_sesion4_sin_distancias/escenario_B/unidades_B.csv":
        ("RM_sesion4_sin_distancias/escenario_B/ElValle_B_sesion4.net", "Claro 700 - B sesion 4"),
}


def texto(s, largo):
    b = s.encode("latin-1")
    assert len(b) <= largo, f"'{s}' tiene más de {largo} caracteres"
    return b.ljust(largo, b" ")


def cadena(s):
    b = s.encode("latin-1")
    return struct.pack("<h", len(b)) + b


def leer_cadena(d, o):
    n = struct.unpack_from("<h", d, o)[0]
    return d[o + 2:o + 2 + n].decode("latin-1"), o + 2 + n


def secciones(d):
    """Posiciones de las partes variables de un .net (de la plantilla o de uno generado)."""
    assert struct.unpack_from("<f", d, 0)[0] == 4000.0
    assert struct.unpack_from("<3h", d, 4) == (N_REDES, N_UNIDADES, N_SISTEMAS)
    o = OFF_RUTAS
    rutas = []
    for _ in range(3):
        s, o = leer_cadena(d, o)
        rutas.append(s)
    fin_rutas = o
    # El bloque que sigue a las rutas cambia de largo según qué rutas de imagen estén llenas,
    # así que las secciones de antena, azimut y elevación se ubican desde el final del archivo:
    # ... azimut | int16 50 + 50 int16 | int16 25, int16 50 | elevación | int32 4000 + landheight.
    fin_elev = d.rfind(struct.pack("<i", 4000))
    ini_elev = fin_elev - 2 * N_UNIDADES * N_REDES
    assert struct.unpack_from("<2h", d, ini_elev - 4) == (N_REDES, N_UNIDADES), "no se encontró la elevación"
    ini_medio = ini_elev - 4 - 2 - 2 * N_UNIDADES
    assert struct.unpack_from("<h", d, ini_medio)[0] == N_UNIDADES, "no se encontró el bloque intermedio"
    ini_azimut = ini_medio - 2 * N_UNIDADES * N_REDES
    # Contador de sistemas (int16 = 25) seguido de 25 nombres de antena que terminan en el azimut.
    for ini_antenas in range(ini_azimut - 2 - 2 * N_SISTEMAS, fin_rutas - 1, -1):
        if struct.unpack_from("<h", d, ini_antenas)[0] != N_SISTEMAS:
            continue
        o, antenas = ini_antenas + 2, []
        try:
            for _ in range(N_SISTEMAS):
                s, o = leer_cadena(d, o)
                antenas.append(s)
        except (UnicodeDecodeError, struct.error):
            continue
        if o == ini_azimut:
            break
    else:
        raise AssertionError("no se encontraron los nombres de antena")
    return dict(rutas=rutas, fin_rutas=fin_rutas, ini_antenas=ini_antenas, antenas=antenas,
                ini_azimut=ini_azimut, ini_medio=ini_medio, ini_elev=ini_elev, fin_elev=fin_elev)


def sistemas(u):
    """Un sistema por combinación de ganancia y altura; el último es el receptor."""
    combos = u[["ganancia_dbi", "altura_antena_m", "potencia_dbm"]].drop_duplicates().itertuples(index=False)
    lista = []
    for g, h, p in combos:
        p_re = p - 10 * math.log10(SUBPORTADORAS)  # potencia por subportadora (RSRP)
        lista.append({"nombre": f"eNB {g:g} dBi {h:g} m", "potencia_w": 10 ** ((p_re - 30) / 10),
                      "umbral": UMBRAL_DBM, "perdida": PERDIDA_LINEA_DB, "ganancia": g,
                      "altura": h, "antena": ANTENA, "clave": (g, h, p)})
    lista.append(RECEPTOR)
    assert len(lista) <= N_SISTEMAS
    return lista


def generar(plantilla, u, nombre_red):
    sis = sistemas(u)
    movil = dict(MOVIL, cota_m=cota(MOVIL["lat"], MOVIL["lon"]))
    u = pd.concat([u, pd.DataFrame([movil])], ignore_index=True)
    d = bytearray(plantilla)
    s = secciones(plantilla)
    assert len(u) <= N_UNIDADES

    # Unidades: se reescribe todo el bloque (las sobrantes quedan como en Radio Mobile).
    estado = plantilla[OFF_UNIDADES + 12:OFF_UNIDADES + 24]
    for i in range(N_UNIDADES):
        o = OFF_UNIDADES + i * LARGO_UNIDAD
        if i < len(u):
            r = u.iloc[i]
            d[o:o + 12] = struct.pack("<3f", r.lon, r.lat, r.cota_m)
            d[o + 24:o + 44] = texto(r.unidad, 20)
        else:
            d[o:o + 12] = struct.pack("<3f", 0, 0, 0)
            d[o + 24:o + 44] = texto(f"Unidad{i + 1:5d}", 20)
        d[o + 12:o + 24] = estado

    # Sistemas.
    for k in range(N_SISTEMAS):
        o = OFF_SISTEMAS + k * LARGO_SISTEMA
        if k < len(sis):
            x = sis[k]
            d[o:o + 20] = struct.pack("<5f", x["potencia_w"], x["umbral"], x["perdida"], x["ganancia"], x["altura"])
            d[o + 20:o + 50] = texto(x["nombre"], 30)
    indice = {x["clave"]: k + 1 for k, x in enumerate(sis) if "clave" in x}

    # Pertenencia a la red 1 (índice 0), sistema, azimut y elevación.
    azimut = [0] * (N_UNIDADES * N_REDES)
    elev = [0] * (N_UNIDADES * N_REDES)
    for i in range(N_UNIDADES):
        for n in range(N_REDES):
            j = i * N_REDES + n
            miembro = i < len(u) and n == 0
            # Como lo guarda Radio Mobile: la primera unidad es de mando, las demás subordinadas.
            d[OFF_ROL + j] = (0x80 if i == 0 else 0x81) if miembro else 0x01
            if not miembro:
                k = 1
            elif u.iloc[i].unidad == MOVIL["unidad"]:
                k = len(sis)  # receptor
            else:
                k = indice[tuple(u.iloc[i][["ganancia_dbi", "altura_antena_m", "potencia_dbm"]])]
            struct.pack_into("<h", d, OFF_SISTEMA_UR + 2 * j, k)
            if miembro:
                azimut[j] = round(10 * u.iloc[i].azimut_deg)

    # Red 1: banda 28, clima continental templado, nombre.
    o = OFF_REDES
    struct.pack_into("<2f", d, o, F_MIN, F_MAX)
    struct.pack_into("<h", d, o + 22, CLIMA_CONTINENTAL_TEMPLADO)
    d[o + 42:o + 72] = texto(nombre_red, 30)

    # Partes variables: rutas, antenas por sistema, azimut y elevación. Las rutas vacías se
    # dejan vacías y las llenas, llenas, porque el largo del bloque siguiente depende de eso.
    rutas = [str(MAPA), str(IMAGEN_MAPA) if s["rutas"][1] else "", s["rutas"][2]]
    antenas = [x["antena"] for x in sis] + [""] * (N_SISTEMAS - len(sis))
    nuevo = (bytes(d[:OFF_RUTAS])
             + b"".join(cadena(r) for r in rutas)
             + plantilla[s["fin_rutas"]:s["ini_antenas"]]
             + struct.pack("<h", N_SISTEMAS) + b"".join(cadena(a) for a in antenas)
             + struct.pack(f"<{len(azimut)}h", *azimut)
             + plantilla[s["ini_medio"]:s["ini_elev"]]
             + struct.pack(f"<{len(elev)}h", *elev)
             + plantilla[s["fin_elev"]:])
    return nuevo, sis


def leer(d):
    """Lectura inversa para verificar lo escrito."""
    s = secciones(d)
    filas = []
    for i in range(N_UNIDADES):
        j = i * N_REDES
        if d[OFF_ROL + j] & 0x80:
            o = OFF_UNIDADES + i * LARGO_UNIDAD
            lon, lat, z = struct.unpack_from("<3f", d, o)
            k = struct.unpack_from("<h", d, OFF_SISTEMA_UR + 2 * j)[0]
            so = OFF_SISTEMAS + (k - 1) * LARGO_SISTEMA
            filas.append({"unidad": d[o + 24:o + 44].decode().strip(), "lat": round(lat, 6), "lon": round(lon, 6),
                          "cota": z, "sistema": d[so + 20:so + 50].decode().strip(),
                          "antena": s["antenas"][k - 1],
                          "azimut": struct.unpack_from("<h", d, s["ini_azimut"] + 2 * j)[0] / 10,
                          "elev": struct.unpack_from("<h", d, s["ini_elev"] + 2 * j)[0] / 10})
    return pd.DataFrame(filas), s


def main():
    plantilla = PLANTILLA.read_bytes()
    MAPA.parent.mkdir(exist_ok=True)
    for csv, (salida, nombre_red) in ESCENARIOS.items():
        u = pd.read_csv(RADIOMOBILE / csv)
        nuevo, sis = generar(plantilla, u, nombre_red)
        ruta = RADIOMOBILE / salida
        ruta.write_bytes(nuevo)
        check, s = leer(nuevo)
        assert len(check) == len(u) + 1 and check.unidad.iloc[-1] == MOVIL["unidad"]
        assert check.sistema.iloc[-1] == RECEPTOR["nombre"]
        assert (check.unidad.values[:-1] == u.unidad.values).all()
        assert (abs(check.azimut.values[:-1] - u.azimut_deg.values) < 0.05).all()
        print(f"{salida}: {len(u)} unidades, {len(sis)} sistemas, {len(nuevo)} B, mapa {s['rutas'][0]}")
    print()
    print(leer((RADIOMOBILE / list(ESCENARIOS.values())[-1][0]).read_bytes())[0].to_string(index=False))


if __name__ == "__main__":
    main()
