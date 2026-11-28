"""Ejecuta 1 → 2 → 3 → 4; se detiene ante el primer error."""
import subprocess
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
for script in ['01_extraccion_api.py','02_scraping_web.py','03_limpieza_datos.py','04_analisis.py']:
    print(f'\nEjecutando {script}',flush=True)
    result=subprocess.run([sys.executable,str(root/script)],cwd=root)
    if result.returncode: raise SystemExit(result.returncode)
