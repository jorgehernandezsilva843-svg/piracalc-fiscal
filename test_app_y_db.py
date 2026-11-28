import os
import unittest
from decimal import Decimal
import database
from app import app


class TestDatabaseYApp(unittest.TestCase):
    def setUp(self):
        # Configurar base de datos de pruebas o cliente de pruebas
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_database_crud(self):
        # Guardar cálculo
        calc_id = database.guardar_calculo(
            cliente_etiqueta="Cliente Prueba Unit",
            regimen="Honorarios / Servicios Profesionales",
            monto_depositado="10000.00",
            tasa_iva="16",
            ret_iva="10.6667",
            ret_isr="10",
            subtotal="10526.32",
            iva_trasladado="1684.21",
            retencion_iva="1122.84",
            retencion_isr="1052.63",
            neto_resultante="10000.06",
            ajuste_aplicado=False,
        )
        self.assertIsInstance(calc_id, int)
        self.assertGreater(calc_id, 0)

        # Obtener historial
        historial = database.obtener_historial()
        ids = [item["id"] for item in historial]
        self.assertIn(calc_id, ids)

        # Buscar el elemento insertado
        item_insertado = next(item for item in historial if item["id"] == calc_id)
        self.assertEqual(item_insertado["cliente_etiqueta"], "Cliente Prueba Unit")
        self.assertEqual(item_insertado["regimen"], "Honorarios / Servicios Profesionales")
        self.assertAlmostEqual(item_insertado["monto_depositado"], 10000.00)

        # Eliminar cálculo
        eliminado = database.eliminar_calculo(calc_id)
        self.assertTrue(eliminado)

        # Verificar que ya no está
        historial_post = database.obtener_historial()
        ids_post = [item["id"] for item in historial_post]
        self.assertNotIn(calc_id, ids_post)

    def test_ruta_inicio(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"PiraCalc", response.data)
        self.assertIn(b"Honorarios / Servicios Profesionales", response.data)
        self.assertIn(b"Subtotal (Base)", response.data)

    def test_api_calcular_sin_guardar(self):
        payload = {
            "monto_depositado": "10000.00",
            "tasa_iva": "16",
            "ret_iva": "10.6667",
            "ret_isr": "10",
            "guardar": False,
        }
        response = self.client.post("/api/calcular", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("subtotal", data)
        self.assertIn("neto_resultante", data)
        self.assertIn("historial", data)
        self.assertEqual(data["neto_resultante"], "10000.00")

    def test_api_calcular_con_guardar_y_delete(self):
        payload = {
            "monto_depositado": "15000.00",
            "tasa_iva": "16",
            "ret_iva": "10.6667",
            "ret_isr": "1.25",
            "cliente_etiqueta": "Empresa Alfa",
            "regimen": "RESICO (Servicios a Persona Moral)",
            "guardar": True,
        }
        response = self.client.post("/api/calcular", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["neto_resultante"], "15000.00")
        self.assertTrue(len(data["historial"]) > 0)

        # Verificar que el registro guardado está en el historial devuelto
        primer_registro = data["historial"][0]
        self.assertEqual(primer_registro["cliente_etiqueta"], "Empresa Alfa")
        id_guardado = primer_registro["id"]

        # Probar DELETE /api/historial/<id>
        del_response = self.client.delete(f"/api/historial/{id_guardado}")
        self.assertEqual(del_response.status_code, 200)
        del_data = del_response.get_json()
        self.assertTrue(del_data["success"])

        # Verificar 404 al intentar borrar de nuevo
        del_response_404 = self.client.delete(f"/api/historial/{id_guardado}")
        self.assertEqual(del_response_404.status_code, 404)

    def test_api_calcular_error_validacion(self):
        # Monto vacío
        response = self.client.post("/api/calcular", json={"monto_depositado": ""})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
