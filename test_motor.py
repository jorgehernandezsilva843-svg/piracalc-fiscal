import unittest
from decimal import Decimal
from motor_fiscal import piramidar_factura


class TestMotorFiscal(unittest.TestCase):
    def test_honorarios_10_isr(self):
        res = piramidar_factura("10000.00", "16", "10.6667", "10")
        self.assertEqual(res["neto_resultante"], Decimal("10000.00"))
        self.assertEqual(res["diferencia_centavos"], Decimal("0.00"))

    def test_resico_1_25_isr(self):
        res = piramidar_factura("10000.00", "16", "10.6667", "1.25")
        self.assertEqual(res["neto_resultante"], Decimal("10000.00"))
        self.assertEqual(res["diferencia_centavos"], Decimal("0.00"))

    def test_tasa_especial_1_50_isr(self):
        res = piramidar_factura("10000.00", "16", "10.6667", "1.50")
        self.assertEqual(res["neto_resultante"], Decimal("10000.00"))
        self.assertEqual(res["diferencia_centavos"], Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()