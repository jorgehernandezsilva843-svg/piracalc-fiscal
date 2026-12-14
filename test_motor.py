import unittest
from decimal import Decimal
from motor_fiscal import piramidar_factura, piramidar_factura_extendida, redondear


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

    def test_extendida_descuento_fijo(self):
        res = piramidar_factura_extendida(
            deposito_neto="11600.00",
            tipo_descuento="monto",
            valor_descuento="500.00",
            tasa_iva="16",
        )
        self.assertEqual(res["descuento"], Decimal("500.00"))
        self.assertEqual(res["base_gravable"], res["subtotal"] - res["descuento"])
        self.assertEqual(res["total_neto"], Decimal("11600.00"))
        self.assertTrue(res["cuadre_exacto"])

    def test_extendida_ieps_e_iva_cascada(self):
        res = piramidar_factura_extendida(
            deposito_neto="12528.00",
            tipo_descuento="ninguno",
            tasa_ieps="8",
            tasa_iva="16",
        )
        ieps_esperado = redondear(res["base_gravable"] * Decimal("0.08"))
        iva_esperado = redondear((res["base_gravable"] + ieps_esperado) * Decimal("0.16"))
        self.assertEqual(res["ieps"], ieps_esperado)
        self.assertEqual(res["iva"], iva_esperado)
        self.assertEqual(res["total_neto"], Decimal("12528.00"))
        self.assertTrue(res["cuadre_exacto"])

    def test_extendida_retencion_cedular_estatal(self):
        res = piramidar_factura_extendida(
            deposito_neto="10000.00",
            tipo_descuento="porcentaje",
            valor_descuento="10",
            tasa_iva="16",
            tasa_ret_iva="10.6667",
            tasa_ret_isr="10",
            tasa_cedular="2",
        )
        cedular_esperado = redondear(res["base_gravable"] * Decimal("0.02"))
        self.assertEqual(res["ret_cedular"], cedular_esperado)
        self.assertEqual(res["total_neto"], Decimal("10000.00"))
        self.assertTrue(res["cuadre_exacto"])


if __name__ == "__main__":
    unittest.main()