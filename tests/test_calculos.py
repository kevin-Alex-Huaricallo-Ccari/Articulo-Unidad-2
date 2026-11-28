import unittest
from datetime import date
from comun import fecha, numero, forward_teorico, efectividad, parsear_csv_bcrp

class Pruebas(unittest.TestCase):
    def test_fechas(self):
        self.assertEqual(fecha('02.Ene.24'),date(2024,1,2))
        self.assertEqual(fecha('Feb24'),date(2024,2,29))
        self.assertEqual(fecha('Feb.2024'),date(2024,2,29))
        self.assertEqual(fecha('Set24'),date(2024,9,30))
        self.assertEqual(fecha('Sep24'),date(2024,9,30))
    def test_ausentes_no_son_cero(self):
        self.assertIsNone(numero('n.d.'))
        self.assertEqual(numero('0'),0)
    def test_forward_tasas_iguales(self):
        self.assertAlmostEqual(forward_teorico(3.75,5,5,30,360),3.75)
    def test_forward_diferencial_positivo(self):
        self.assertGreater(forward_teorico(3.75,6,3,30,360),3.75)
    def test_HE_cobertura_sin_variacion(self):
        self.assertEqual(efectividad([1,2,3],[0,0,0]),1)
        self.assertEqual(efectividad([1,2,3],[1,2,3]),0)
    def test_HE_varianza_cero(self):
        with self.assertRaises(ValueError): efectividad([1,1,1],[0,0,0])
    def test_csv(self):
        data='Fecha,Compras,Ventas\nEne24,10,20\nFeb24,n.d.,30\n'.encode()
        result=parsear_csv_bcrp(data,['a','b'])
        self.assertEqual(result[0],{'fecha':'2024-01-31','a':'10','b':'20'})
        self.assertEqual(len(result),2)
    def test_rechaza_html(self):
        with self.assertRaises(ValueError): parsear_csv_bcrp(b'<html>Error</html>',['a'])

if __name__=='__main__': unittest.main()
