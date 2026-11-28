"""Pruebas con datos sintéticos en carpeta temporal; nunca alteran datos reales."""
import csv
import importlib.util
import json
import math
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1]


def module_limpieza():
    spec = importlib.util.spec_from_file_location('limpieza', SOURCE/'03_limpieza_datos.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Integracion(unittest.TestCase):
    def test_rezago_mensual_y_arrastre(self):
        align = module_limpieza().alinear_saldos
        dates = [date(2014,12,31),date(2015,1,5),date(2015,2,2),
                 date(2015,3,2),date(2025,1,2),date(2025,12,1)]
        monthly = [
            {'periodo_referencia':'2014-12-31','posicion_neta_forwards':'-7'},
            {'periodo_referencia':'2015-01-31','posicion_neta_forwards':'-8'},
            {'periodo_referencia':'2015-02-28','posicion_neta_forwards':''},
            {'periodo_referencia':'2024-12-31','posicion_neta_forwards':'-10'},
            {'periodo_referencia':'2025-11-30','posicion_neta_forwards':'-11'}]
        events = align(dates, monthly)
        self.assertIsNone(events[dates[0]])
        self.assertEqual([events[d][1]['posicion_neta_forwards'] for d in dates[1:]],
                         ['-7','-8','-8','-10','-11'])
        self.assertEqual(events[dates[1]][0],date(2015,1,1))
        self.assertEqual(events[dates[4]][0],date(2025,1,1))
        for d, event in events.items():
            if event:
                self.assertLessEqual(event[0],d)
                ref=date.fromisoformat(event[1]['periodo_referencia'])
                self.assertLess((ref.year,ref.month),(d.year,d.month))

    def test_pipeline_premuestra_y_cierre(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ('comun.py','config.json','03_limpieza_datos.py','04_analisis.py'):
                shutil.copy2(SOURCE/name,root/name)
            c=json.loads((root/'config.json').read_text(encoding='utf-8'))
            c['inicio_premuestra_diaria']='2014-12-01'
            c['ventana_volatilidad_dias']=2
            (root/'config.json').write_text(json.dumps(c),encoding='utf-8')
            raw=root/'datos_crudos'
            raw.mkdir()
            (raw/'paso01.json').write_text(json.dumps({'config':c,'fecha_descarga_utc':'prueba'}))
            (raw/'paso02.json').write_text(json.dumps({'config':c}))
            (raw/'bcrp_saldos_pagina_original.html.fuente.json').write_text(
                json.dumps({'descarga_utc':'prueba'}))
            with (raw/'bcrp_crudo.csv').open('w',newline='') as f:
                w=csv.writer(f)
                w.writerow(['fecha','tc_spot','tasa_mn','tasa_me'])
                for d,s in [('2014-12-29',3.0),('2014-12-30',3.1),('2014-12-31',3.2),
                            ('2015-01-05',3.3),('2015-02-02',3.4),('2015-03-02',3.5),
                            ('2025-01-02',3.6),('2025-12-01',3.7),('2025-12-31',3.8),
                            ('2026-01-02',3.9)]:
                    w.writerow([d,s,5,5])
            with (raw/'bcrp_derivados_crudo.csv').open('w',newline='') as f:
                w=csv.writer(f)
                w.writerow(['periodo_referencia','fecha_publicacion','fecha_disponibilidad',
                            'saldo_compras','saldo_ventas','posicion_neta_forwards',
                            'saldo_bruto_calculado','unidad','fuente'])
                for period,net in [('2014-12-31',-7),('2015-01-31',-8),
                                   ('2024-12-31',-10),('2025-11-30',-11)]:
                    w.writerow([period,'','',100,200,net,300,'millones USD','BCRP'])
            for script in ('03_limpieza_datos.py','04_analisis.py'):
                result=subprocess.run([sys.executable,str(root/script)],
                                      capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
            with (root/'datos_procesados/datos_procesados_2024200502H.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),6)
            self.assertEqual(rows[0]['fecha'],'2015-01-05')
            self.assertEqual(rows[-1]['fecha'],'2025-12-31')
            self.assertEqual(rows[0]['saldo_forwards'],'-7.0')
            self.assertEqual(rows[0]['periodo_referencia_saldo'],'2014-12-31')
            self.assertEqual(rows[0]['fecha_disponibilidad_supuesta_saldo'],'2015-01-01')
            self.assertEqual(rows[2]['antiguedad_meses_saldo'],'2')
            self.assertEqual(rows[2]['saldo_t1_exacto'],'False')
            self.assertEqual(rows[3]['saldo_forwards'],'-10.0')
            self.assertEqual(rows[-1]['saldo_forwards'],'-11.0')
            expected=statistics.stdev([math.log(3.2/3.1),math.log(3.3/3.2)])*math.sqrt(252)*100
            self.assertAlmostEqual(float(rows[0]['volatilidad_spot']),expected)
            self.assertAlmostEqual(float(rows[0]['tc_forward_teorico']),3.3)
            self.assertAlmostEqual(float(rows[0]['punto_swap_teorico']),0)
            quality=json.loads((root/'datos_procesados/calidad.json').read_text(encoding='utf-8'))
            self.assertGreater(quality['filas_saldo_antiguedad_mayor_un_mes'],0)
            metrics=json.loads((root/'salidas/efectividad_teorica.json').read_text(encoding='utf-8'))
            self.assertGreater(metrics['excluidas_vencimiento_fuera_periodo'],0)
            with (root/'datos_procesados/saldos_mensuales_limpios.csv').open(encoding='utf-8-sig') as f:
                self.assertTrue(all(c['inicio'][:7]<=r['periodo_referencia'][:7]<=c['fin'][:7]
                                    for r in csv.DictReader(f)))


if __name__=='__main__':
    unittest.main()
