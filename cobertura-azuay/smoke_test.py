"""Prueba de humo: arranca la app en un cliente de test y verifica rutas y API.
Uso: python smoke_test.py  (requiere data/processed ya generado)."""
import json
from app import app

c = app.test_client()


def chk(nombre, resp, *, json_key=None):
    ok = resp.status_code == 200
    extra = ""
    if ok and json_key:
        try:
            data = resp.get_json()
            extra = f" | {json_key}={data.get(json_key)!r}"
        except Exception as e:
            ok, extra = False, f" | json error: {e}"
    print(f"  [{'OK ' if ok else 'FAIL'}] {nombre} -> {resp.status_code}{extra}")
    return ok


print("== Smoke test ==")
todo = True
todo &= chk("GET /", c.get("/"))
todo &= chk("GET /archivos", c.get("/archivos"))
todo &= chk("GET /roadmap", c.get("/roadmap"))
todo &= chk("GET /cronograma", c.get("/cronograma"))
todo &= chk("GET /health", c.get("/health"), json_key="capas")
todo &= chk("GET /api/meta", c.get("/api/meta"), json_key="n_parroquias")
todo &= chk("GET /api/ranking", c.get("/api/ranking"))
# Punto en el centro de Cuenca (cobertura esperada)
r = c.get("/api/punto?lat=-2.9006&lon=-79.0045")
todo &= chk("GET /api/punto (Cuenca)", r, json_key="recomendado")
# PMTiles con range request
r = c.get("/data/cobertura.pmtiles", headers={"Range": "bytes=0-99"})
todo &= chk("GET /data/cobertura.pmtiles (range)", r) or r.status_code == 206
print("  [%s] range status:" % ("OK " if r.status_code in (200, 206) else "FAIL"), r.status_code,
      "| Accept-Ranges:", r.headers.get("Accept-Ranges"))

print("== %s ==" % ("TODO OK" if todo else "HUBO FALLOS"))
