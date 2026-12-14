import csv
import io
import sqlite3
from decimal import InvalidOperation
from flask import Flask, jsonify, redirect, render_template, request, send_file
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from motor_fiscal import piramidar_factura, piramidar_factura_extendida
from database import (
    eliminar_calculo,
    eliminar_cliente,
    eliminar_perfil,
    guardar_calculo,
    guardar_cliente,
    guardar_perfil,
    obtener_cliente_por_id,
    obtener_clientes,
    obtener_historial,
    obtener_perfiles,
    vaciar_historial,
)

app = Flask(__name__)


@app.route("/")
def inicio():
    historial = obtener_historial()
    perfiles = obtener_perfiles()
    clientes = obtener_clientes()
    return render_template(
        "index.html", historial=historial, perfiles=perfiles, clientes=clientes
    )


@app.route("/api/historial", methods=["GET"])
def api_obtener_historial():
    return jsonify(obtener_historial())


@app.route("/api/calcular", methods=["POST"])
def calcular():
    datos = request.get_json() or {}
    try:
        monto_depositado = datos.get("monto_depositado")
        if monto_depositado is None or str(monto_depositado).strip() == "":
            return jsonify({"error": "El monto depositado es obligatorio."}), 400

        tasa_iva = datos.get("tasa_iva", "16")
        ret_iva = datos.get("ret_iva", "10.6667")
        ret_isr = datos.get("ret_isr", "10")

        resultado = piramidar_factura(
            monto_depositado=monto_depositado,
            tasa_iva=tasa_iva,
            ret_iva=ret_iva,
            ret_isr=ret_isr,
        )

        cliente_etiqueta = datos.get("cliente_etiqueta", "").strip()
        regimen = datos.get("regimen", "").strip()
        guardar = datos.get("guardar", False)

        if guardar:
            guardar_calculo(
                cliente_etiqueta=cliente_etiqueta or "Sin etiqueta",
                regimen=regimen or "Personalizado",
                monto_depositado=resultado["neto_resultante"],
                tasa_iva=tasa_iva,
                ret_iva=ret_iva,
                ret_isr=ret_isr,
                subtotal=resultado["subtotal"],
                iva_trasladado=resultado["iva_trasladado"],
                retencion_iva=resultado["retencion_iva"],
                retencion_isr=resultado["retencion_isr"],
                neto_resultante=resultado["neto_resultante"],
                ajuste_aplicado=resultado["ajuste_aplicado"],
            )

        respuesta = {
            "subtotal": str(resultado["subtotal"]),
            "iva_trasladado": str(resultado["iva_trasladado"]),
            "retencion_iva": str(resultado["retencion_iva"]),
            "retencion_isr": str(resultado["retencion_isr"]),
            "neto_resultante": str(resultado["neto_resultante"]),
            "diferencia_centavos": str(resultado.get("diferencia_centavos", "0.00")),
            "ajuste_aplicado": bool(resultado["ajuste_aplicado"]),
            "historial": obtener_historial(),
        }
        return jsonify(respuesta)

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error inesperado al calcular: {str(e)}"}), 500


@app.route("/api/calcular-extendido", methods=["POST"])
def calcular_extendido():
    datos = request.get_json(silent=True) or {}
    try:
        deposito_neto = datos.get("deposito_neto")
        if deposito_neto is None or str(deposito_neto).strip() == "":
            return jsonify({"error": "El depósito neto es obligatorio."}), 400

        def _campo_num(clave: str, default: str) -> str | float:
            val = datos.get(clave)
            if val is None or str(val).strip() == "":
                return default
            return val

        tipo_descuento = datos.get("tipo_descuento", "ninguno")
        valor_descuento = _campo_num("valor_descuento", "0")
        tasa_ieps = _campo_num("tasa_ieps", "0")
        tasa_iva = _campo_num("tasa_iva", "16")
        tasa_ret_iva = _campo_num("tasa_ret_iva", "0")
        tasa_ret_isr = _campo_num("tasa_ret_isr", "0")
        tasa_cedular = _campo_num("tasa_cedular", "0")

        resultado = piramidar_factura_extendida(
            deposito_neto=deposito_neto,
            tipo_descuento=tipo_descuento,
            valor_descuento=valor_descuento,
            tasa_ieps=tasa_ieps,
            tasa_iva=tasa_iva,
            tasa_ret_iva=tasa_ret_iva,
            tasa_ret_isr=tasa_ret_isr,
            tasa_cedular=tasa_cedular,
        )

        respuesta = {
            "subtotal": str(resultado["subtotal"]),
            "descuento": str(resultado["descuento"]),
            "base_gravable": str(resultado["base_gravable"]),
            "ieps": str(resultado["ieps"]),
            "iva": str(resultado["iva"]),
            "ret_iva": str(resultado["ret_iva"]),
            "ret_isr": str(resultado["ret_isr"]),
            "ret_cedular": str(resultado["ret_cedular"]),
            "total_neto": str(resultado["total_neto"]),
            "ajuste_aplicado": bool(resultado["ajuste_aplicado"]),
            "cuadre_exacto": bool(resultado["cuadre_exacto"]),
        }
        return jsonify(respuesta)

    except (ValueError, InvalidOperation) as e:
        return jsonify({"error": f"Parámetros inválidos: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": f"Error inesperado al calcular: {str(e)}"}), 500


@app.route("/api/historial/<int:id_calculo>", methods=["DELETE"])
def api_eliminar_calculo(id_calculo: int):
    exito = eliminar_calculo(id_calculo)
    if exito:
        return jsonify({"success": True, "historial": obtener_historial()})
    return jsonify({"error": "No se encontró el registro a eliminar."}), 404


@app.route("/api/historial/vaciar", methods=["DELETE"])
def api_vaciar_historial():
    try:
        eliminados = vaciar_historial()
        return jsonify({"success": True, "eliminados": eliminados, "historial": []})
    except Exception as e:
        return jsonify({"error": f"Error al vaciar el historial: {str(e)}"}), 500


# --- Rutas de Catálogo de Clientes Frecuentes ---


@app.route("/api/clientes", methods=["GET"])
def api_obtener_clientes():
    try:
        return jsonify(obtener_clientes())
    except Exception as e:
        return jsonify({"error": f"Error al consultar clientes: {str(e)}"}), 500


@app.route("/api/clientes", methods=["POST"])
def api_guardar_cliente():
    datos = request.get_json(silent=True) or {}
    rfc_raw = str(datos.get("rfc") or "")
    rfc = "".join(rfc_raw.split()).upper()
    razon_social = str(datos.get("razon_social") or "").strip()

    if not rfc or not razon_social:
        return (
            jsonify({"error": "El RFC y la Razón Social son obligatorios."}),
            400,
        )

    def _num(clave: str, default: float) -> float:
        val = datos.get(clave)
        if val is None or str(val).strip() == "":
            return default
        return float(val)

    try:
        regimen_fiscal = (
            str(datos.get("regimen_fiscal") or "").strip() or "RESICO"
        )
        uso_cfdi = (
            str(datos.get("uso_cfdi") or "").strip() or "G03 - Gastos en general"
        )
        tasa_iva = _num("tasa_iva", 16.0)
        tasa_ieps = _num("tasa_ieps", 0.0)
        tasa_ret_iva = _num("tasa_ret_iva", 0.0)
        tasa_ret_isr = _num("tasa_ret_isr", 1.25)
        tasa_cedular = _num("tasa_cedular", 0.0)

        if any(
            t < 0
            for t in (tasa_iva, tasa_ieps, tasa_ret_iva, tasa_ret_isr, tasa_cedular)
        ):
            return (
                jsonify({"error": "Las tasas porcentuales no pueden ser negativas."}),
                400,
            )

        nuevo_id = guardar_cliente(
            rfc=rfc,
            razon_social=razon_social,
            regimen_fiscal=regimen_fiscal,
            uso_cfdi=uso_cfdi,
            tasa_iva=tasa_iva,
            tasa_ieps=tasa_ieps,
            tasa_ret_iva=tasa_ret_iva,
            tasa_ret_isr=tasa_ret_isr,
            tasa_cedular=tasa_cedular,
        )
        cliente_creado = obtener_cliente_por_id(nuevo_id)
        return (
            jsonify(
                {
                    "success": True,
                    "cliente": cliente_creado,
                    "clientes": obtener_clientes(),
                }
            ),
            201,
        )
    except ValueError as e:
        return jsonify({"error": f"Datos numéricos inválidos: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": f"Error al guardar cliente: {str(e)}"}), 500


@app.route("/api/clientes/<int:cliente_id>", methods=["DELETE"])
def api_eliminar_cliente(cliente_id: int):
    try:
        exito = eliminar_cliente(cliente_id)
        if exito:
            return jsonify({"success": True, "clientes": obtener_clientes()})
        return jsonify({"error": "No se encontró el cliente a eliminar."}), 404
    except Exception as e:
        return jsonify({"error": f"Error al eliminar cliente: {str(e)}"}), 500


# --- Rutas de Perfiles Fiscales Personalizados ---


@app.route("/api/perfiles", methods=["GET"])
def api_obtener_perfiles():
    return jsonify(obtener_perfiles())


@app.route("/api/perfiles", methods=["POST"])
def api_guardar_perfil():
    datos = request.get_json() or {}
    nombre = datos.get("nombre", "").strip()
    tasa_iva = datos.get("tasa_iva", "").strip()
    ret_iva = datos.get("ret_iva", "").strip()
    ret_isr = datos.get("ret_isr", "").strip()

    if not nombre:
        return jsonify({"error": "El nombre del perfil es obligatorio."}), 400

    try:
        nuevo_id = guardar_perfil(
            nombre=nombre,
            tasa_iva=tasa_iva or "0",
            ret_iva=ret_iva or "0",
            ret_isr=ret_isr or "0",
        )
        return (
            jsonify(
                {
                    "success": True,
                    "id": nuevo_id,
                    "perfiles": obtener_perfiles(),
                }
            ),
            201,
        )
    except sqlite3.IntegrityError:
        return (
            jsonify(
                {"error": f"Ya existe un perfil fiscal con el nombre '{nombre}'."}
            ),
            400,
        )
    except Exception as e:
        return (
            jsonify({"error": f"Error al guardar el perfil: {str(e)}"}),
            500,
        )


@app.route("/api/perfiles/<int:id_perfil>", methods=["DELETE"])
def api_eliminar_perfil(id_perfil: int):
    exito = eliminar_perfil(id_perfil)
    if exito:
        return jsonify({"success": True, "perfiles": obtener_perfiles()})
    return jsonify({"error": "No se encontró el perfil fiscal a eliminar."}), 404


# --- Rutas de Exportación a Excel y CSV ---


@app.route("/exportar/excel", methods=["GET"])
def exportar_excel():
    historial = obtener_historial()

    # Si el historial está vacío, redirigir con alerta amigable
    if not historial:
        return redirect("/?alerta_vacio=1")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Historial CFDI"

    encabezados = [
        "Fecha",
        "Cliente/Referencia",
        "Régimen",
        "Monto Depositado",
        "% IVA",
        "% Ret. IVA",
        "% Ret. ISR",
        "Factor Divisor Aplicado",
        "Subtotal Base",
        "IVA Trasladado",
        "Retención IVA",
        "Retención ISR",
        "Total Neto",
        "Observación de Redondeo",
    ]
    ws.append(encabezados)

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(
        start_color="1E3A8A", end_color="1E3A8A", fill_type="solid"
    )

    for col_idx in range(1, len(encabezados) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    format_moneda = "$#,##0.00"
    format_porcentaje = "0.00##"
    format_factor = "0.000000"

    for item in historial:
        row_num = ws.max_row + 1
        tasa_iva = float(item["tasa_iva"])
        ret_iva = float(item["ret_iva"])
        ret_isr = float(item["ret_isr"])
        factor = round(1.0 + (tasa_iva - ret_iva - ret_isr) / 100.0, 6)
        observacion = (
            "Ajuste ±$0.01 aplicado"
            if item["ajuste_aplicado"]
            else "Cálculo exacto"
        )

        fila = [
            item["fecha"],
            item["cliente_etiqueta"] or "Sin etiqueta",
            item["regimen"] or "Personalizado",
            float(item["monto_depositado"]),
            tasa_iva,
            ret_iva,
            ret_isr,
            factor,
            float(item["subtotal"]),
            f"=ROUND(I{row_num}*E{row_num}/100, 2)",
            f"=ROUND(I{row_num}*F{row_num}/100, 2)",
            f"=ROUND(I{row_num}*G{row_num}/100, 2)",
            f"=I{row_num}+J{row_num}-K{row_num}-L{row_num}",
            observacion,
        ]
        ws.append(fila)

        # Formatos numéricos de moneda y porcentajes
        ws.cell(row=row_num, column=4).number_format = format_moneda
        ws.cell(row=row_num, column=5).number_format = format_porcentaje
        ws.cell(row=row_num, column=6).number_format = format_porcentaje
        ws.cell(row=row_num, column=7).number_format = format_porcentaje
        ws.cell(row=row_num, column=8).number_format = format_factor
        ws.cell(row=row_num, column=9).number_format = format_moneda
        ws.cell(row=row_num, column=10).number_format = format_moneda
        ws.cell(row=row_num, column=11).number_format = format_moneda
        ws.cell(row=row_num, column=12).number_format = format_moneda
        ws.cell(row=row_num, column=13).number_format = format_moneda
        ws.cell(row=row_num, column=14).alignment = Alignment(horizontal="center")

    # Ajuste automático del ancho de columnas
    for col in ws.columns:
        max_len = 0
        for cell in col:
            val_str = str(cell.value or "")
            # Las fórmulas pueden ser más largas que su resultado, calculamos ancho razonable
            if val_str.startswith("="):
                max_len = max(max_len, 14)
            else:
                max_len = max(max_len, len(val_str))
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Historial_PiraCalc.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/exportar/csv", methods=["GET"])
def exportar_csv():
    historial = obtener_historial()

    if not historial:
        return redirect("/?alerta_vacio=1")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Fecha",
            "Cliente/Referencia",
            "Régimen",
            "Monto Depositado",
            "% IVA",
            "% Ret. IVA",
            "% Ret. ISR",
            "Factor Divisor Aplicado",
            "Subtotal Base",
            "IVA Trasladado",
            "Retención IVA",
            "Retención ISR",
            "Total Neto",
            "Observación de Redondeo",
        ]
    )

    for item in historial:
        tasa_iva = float(item["tasa_iva"])
        ret_iva = float(item["ret_iva"])
        ret_isr = float(item["ret_isr"])
        factor = round(1.0 + (tasa_iva - ret_iva - ret_isr) / 100.0, 6)
        observacion = (
            "Ajuste ±$0.01 aplicado"
            if item["ajuste_aplicado"]
            else "Cálculo exacto"
        )
        writer.writerow(
            [
                item["fecha"],
                item["cliente_etiqueta"] or "Sin etiqueta",
                item["regimen"] or "Personalizado",
                f"{float(item['monto_depositado']):.2f}",
                f"{tasa_iva:.4f}",
                f"{ret_iva:.4f}",
                f"{ret_isr:.4f}",
                f"{factor:.6f}",
                f"{float(item['subtotal']):.2f}",
                f"{float(item['iva_trasladado']):.2f}",
                f"{float(item['retencion_iva']):.2f}",
                f"{float(item['retencion_isr']):.2f}",
                f"{float(item['neto_resultante']):.2f}",
                observacion,
            ]
        )

    # utf-8-sig para que Excel en Windows/Mac lea correctamente tildes y caracteres especiales
    csv_bytes = output.getvalue().encode("utf-8-sig")

    return send_file(
        io.BytesIO(csv_bytes),
        as_attachment=True,
        download_name="Historial_PiraCalc.csv",
        mimetype="text/csv",
    )


if __name__ == "__main__":
    app.run(debug=True)
