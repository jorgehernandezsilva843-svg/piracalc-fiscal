import io
import os
import unittest
from decimal import Decimal
import openpyxl

import database
from app import app


class TestDatabaseYApp(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_database_crud(self):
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

        historial = database.obtener_historial()
        ids = [item["id"] for item in historial]
        self.assertIn(calc_id, ids)

        item_insertado = next(item for item in historial if item["id"] == calc_id)
        self.assertEqual(item_insertado["cliente_etiqueta"], "Cliente Prueba Unit")
        self.assertEqual(item_insertado["regimen"], "Honorarios / Servicios Profesionales")
        self.assertAlmostEqual(item_insertado["monto_depositado"], 10000.00)

        eliminado = database.eliminar_calculo(calc_id)
        self.assertTrue(eliminado)

        historial_post = database.obtener_historial()
        ids_post = [item["id"] for item in historial_post]
        self.assertNotIn(calc_id, ids_post)

    def test_perfiles_database_crud(self):
        nombre_test = "Perfil Test Unittest"
        # Limpiar si ya existiera
        for p in database.obtener_perfiles():
            if p["nombre"] == nombre_test:
                database.eliminar_perfil(p["id"])

        perfil_id = database.guardar_perfil(
            nombre=nombre_test,
            tasa_iva="16",
            ret_iva="10.6667",
            ret_isr="2.5",
        )
        self.assertIsInstance(perfil_id, int)

        perfiles = database.obtener_perfiles()
        nombres = [p["nombre"] for p in perfiles]
        self.assertIn(nombre_test, nombres)

        p_obj = next(p for p in perfiles if p["id"] == perfil_id)
        self.assertEqual(p_obj["ret_isr"], "2.5")

        eliminado = database.eliminar_perfil(perfil_id)
        self.assertTrue(eliminado)

        perfiles_post = database.obtener_perfiles()
        ids_post = [p["id"] for p in perfiles_post]
        self.assertNotIn(perfil_id, ids_post)

    def test_ruta_inicio(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"PiraCalc", response.data)
        self.assertIn(b"Honorarios / Servicios Profesionales", response.data)
        self.assertIn(b"Subtotal (Base)", response.data)
        self.assertIn(b"Mis Perfiles Guardados", response.data)
        self.assertIn(b"/exportar/excel", response.data)
        self.assertIn(b"/exportar/csv", response.data)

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

        primer_registro = data["historial"][0]
        self.assertEqual(primer_registro["cliente_etiqueta"], "Empresa Alfa")
        id_guardado = primer_registro["id"]

        del_response = self.client.delete(f"/api/historial/{id_guardado}")
        self.assertEqual(del_response.status_code, 200)
        del_data = del_response.get_json()
        self.assertTrue(del_data["success"])

        del_response_404 = self.client.delete(f"/api/historial/{id_guardado}")
        self.assertEqual(del_response_404.status_code, 404)

    def test_api_perfiles_endpoints(self):
        nombre_p = "Perfil API Test"
        payload = {
            "nombre": nombre_p,
            "tasa_iva": "16",
            "ret_iva": "8",
            "ret_isr": "5",
        }
        post_resp = self.client.post("/api/perfiles", json=payload)
        self.assertEqual(post_resp.status_code, 201)
        post_data = post_resp.get_json()
        self.assertTrue(post_data["success"])
        nuevo_id = post_data["id"]

        get_resp = self.client.get("/api/perfiles")
        self.assertEqual(get_resp.status_code, 200)
        perfiles = get_resp.get_json()
        self.assertTrue(any(p["id"] == nuevo_id for p in perfiles))

        dup_resp = self.client.post("/api/perfiles", json=payload)
        self.assertEqual(dup_resp.status_code, 400)

        del_resp = self.client.delete(f"/api/perfiles/{nuevo_id}")
        self.assertEqual(del_resp.status_code, 200)
        del_data = del_resp.get_json()
        self.assertTrue(del_data["success"])

    def test_exportar_excel(self):
        # Guardar un registro para asegurar contenido
        database.guardar_calculo(
            cliente_etiqueta="Cliente Auditoria",
            regimen="Honorarios",
            monto_depositado="5000.00",
            tasa_iva="16",
            ret_iva="10.6667",
            ret_isr="10",
            subtotal="5263.16",
            iva_trasladado="842.11",
            retencion_iva="561.42",
            retencion_isr="526.32",
            neto_resultante="5000.00",
            ajuste_aplicado=False,
        )

        response = self.client.get("/exportar/excel")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Content-Disposition"),
            "attachment; filename=Historial_PiraCalc.xlsx",
        )
        self.assertIn("application/vnd.openxmlformats", response.content_type)

        wb = openpyxl.load_workbook(io.BytesIO(response.data))
        ws = wb.active
        self.assertEqual(ws.title, "Historial CFDI")

        # Verificar encabezados
        header_vals = [cell.value for cell in ws[1]]
        self.assertIn("Factor Divisor Aplicado", header_vals)
        self.assertIn("Observación de Redondeo", header_vals)
        self.assertIn("Subtotal Base", header_vals)
        self.assertIn("Total Neto", header_vals)
        self.assertTrue(ws.cell(row=1, column=1).font.bold)

        # Fila 2: Verificar fórmulas de Excel dinámicas
        fila2_iva_formula = ws.cell(row=2, column=10).value
        fila2_ret_iva_formula = ws.cell(row=2, column=11).value
        fila2_ret_isr_formula = ws.cell(row=2, column=12).value
        fila2_neto_formula = ws.cell(row=2, column=13).value
        fila2_observacion = ws.cell(row=2, column=14).value

        self.assertEqual(fila2_iva_formula, "=ROUND(I2*E2/100, 2)")
        self.assertEqual(fila2_ret_iva_formula, "=ROUND(I2*F2/100, 2)")
        self.assertEqual(fila2_ret_isr_formula, "=ROUND(I2*G2/100, 2)")
        self.assertEqual(fila2_neto_formula, "=I2+J2-K2-L2")
        self.assertIn(fila2_observacion, ["Cálculo exacto", "Ajuste ±$0.01 aplicado"])

        # Formato numérico de factor y moneda
        self.assertEqual(ws.cell(row=2, column=8).number_format, "0.000000")
        self.assertEqual(ws.cell(row=2, column=4).number_format, "$#,##0.00")
        self.assertEqual(ws.cell(row=2, column=9).number_format, "$#,##0.00")

    def test_exportar_excel_historial_vacio(self):
        # Vaciar historial temporalmente para probar redirección con alerta
        with database.obtener_conexion() as conn:
            conn.execute("DELETE FROM historial_calculos")
            conn.commit()

        response = self.client.get("/exportar/excel")
        # Debe redirigir con alerta_vacio=1
        self.assertEqual(response.status_code, 302)
        self.assertIn("/?alerta_vacio=1", response.headers.get("Location"))

    def test_exportar_csv(self):
        # Guardar cálculo para probar CSV
        database.guardar_calculo(
            cliente_etiqueta="Cliente CSV Test",
            regimen="Honorarios",
            monto_depositado="5000.00",
            tasa_iva="16",
            ret_iva="10.6667",
            ret_isr="10",
            subtotal="5263.16",
            iva_trasladado="842.11",
            retencion_iva="561.42",
            retencion_isr="526.32",
            neto_resultante="5000.00",
            ajuste_aplicado=False,
        )

        response = self.client.get("/exportar/csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Content-Disposition"),
            "attachment; filename=Historial_PiraCalc.csv",
        )
        self.assertTrue(response.data.startswith(b"\xef\xbb\xbf"))
        decoded_text = response.data.decode("utf-8-sig")
        self.assertIn("Factor Divisor Aplicado", decoded_text)
        self.assertIn("Observación de Redondeo", decoded_text)

    def test_api_calcular_extendido(self):
        payload = {
            "deposito_neto": "12528.00",
            "tipo_descuento": "monto",
            "valor_descuento": "500.00",
            "tasa_ieps": "8",
            "tasa_iva": "16",
            "tasa_ret_iva": "0",
            "tasa_ret_isr": "0",
            "tasa_cedular": "0",
        }
        response = self.client.post("/api/calcular-extendido", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["total_neto"], "12528.00")
        self.assertEqual(data["descuento"], "500.00")
        self.assertTrue(data["cuadre_exacto"])
        for clave in (
            "subtotal",
            "descuento",
            "base_gravable",
            "ieps",
            "iva",
            "ret_iva",
            "ret_isr",
            "ret_cedular",
            "total_neto",
            "ajuste_aplicado",
            "cuadre_exacto",
        ):
            self.assertIn(clave, data)

    def test_api_calcular_extendido_validacion(self):
        resp_vacio = self.client.post("/api/calcular-extendido", json={})
        self.assertEqual(resp_vacio.status_code, 400)

        resp_invalido = self.client.post(
            "/api/calcular-extendido",
            json={"deposito_neto": "abc", "tipo_descuento": "ninguno"},
        )
        self.assertEqual(resp_invalido.status_code, 400)

    def test_clientes_crud_y_api(self):
        # Crear dos clientes en orden inverso al alfabético para verificar orden
        resp_z = self.client.post(
            "/api/clientes",
            json={
                "rfc": " zzz010101aaa ",
                "razon_social": "Zeta Servicios S.A.",
                "regimen_fiscal": "RESICO",
                "uso_cfdi": "G03 - Gastos en general",
                "tasa_iva": "16",
                "tasa_ieps": "8",
                "tasa_ret_iva": "0",
                "tasa_ret_isr": "1.25",
                "tasa_cedular": "2",
            },
        )
        self.assertEqual(resp_z.status_code, 201)
        data_z = resp_z.get_json()
        self.assertTrue(data_z["success"])
        self.assertEqual(data_z["cliente"]["rfc"], "ZZZ010101AAA")
        id_z = data_z["cliente"]["id"]

        resp_a = self.client.post(
            "/api/clientes",
            json={
                "rfc": "aaa010101zzz",
                "razon_social": "Alfa Consultores S.C.",
            },
        )
        self.assertEqual(resp_a.status_code, 201)
        id_a = resp_a.get_json()["cliente"]["id"]

        # Validación de campos vacíos
        resp_err = self.client.post(
            "/api/clientes", json={"rfc": "", "razon_social": ""}
        )
        self.assertEqual(resp_err.status_code, 400)

        # Listar clientes (GET /api/clientes) y verificar orden alfabético
        get_resp = self.client.get("/api/clientes")
        self.assertEqual(get_resp.status_code, 200)
        clientes = get_resp.get_json()
        razones = [c["razon_social"] for c in clientes]
        self.assertIn("Alfa Consultores S.C.", razones)
        self.assertIn("Zeta Servicios S.A.", razones)
        self.assertLess(
            razones.index("Alfa Consultores S.C."),
            razones.index("Zeta Servicios S.A."),
        )

        # Eliminar cliente individual (DELETE /api/clientes/<id>)
        del_resp = self.client.delete(f"/api/clientes/{id_z}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.get_json()["success"])

        del_resp_a = self.client.delete(f"/api/clientes/{id_a}")
        self.assertEqual(del_resp_a.status_code, 200)

        # Verificar 404 al intentar borrar cliente inexistente
        del_404 = self.client.delete(f"/api/clientes/{id_z}")
        self.assertEqual(del_404.status_code, 404)

    def test_vaciar_historial(self):
        # Insertar al menos dos registros en historial
        database.guardar_calculo(
            cliente_etiqueta="Cliente Vaciar 1",
            regimen="RESICO",
            monto_depositado="1000.00",
            tasa_iva="16",
            ret_iva="0",
            ret_isr="1.25",
            subtotal="871.46",
            iva_trasladado="139.43",
            retencion_iva="0.00",
            retencion_isr="10.89",
            neto_resultante="1000.00",
            ajuste_aplicado=False,
        )
        database.guardar_calculo(
            cliente_etiqueta="Cliente Vaciar 2",
            regimen="Honorarios",
            monto_depositado="2000.00",
            tasa_iva="16",
            ret_iva="10.6667",
            ret_isr="10",
            subtotal="2097.90",
            iva_trasladado="335.66",
            retencion_iva="223.78",
            retencion_isr="209.79",
            neto_resultante="1999.99",
            ajuste_aplicado=False,
        )
        self.assertGreaterEqual(len(database.obtener_historial()), 2)

        # Llamar DELETE /api/historial/vaciar
        resp = self.client.delete("/api/historial/vaciar")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["historial"], [])
        self.assertEqual(len(database.obtener_historial()), 0)


if __name__ == "__main__":
    unittest.main()
