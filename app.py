import csv
import io
import sqlite3
from flask import Flask, jsonify, render_template, request, send_file
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from motor_fiscal import piramidar_factura
from database import (
    eliminar_calculo,
    eliminar_perfil,
    guardar_calculo,
    guardar_perfil,
    obtener_historial,
    obtener_perfiles,
)

app = Flask(__name__)


@app.route("/")
def inicio():
    historial = obtener_historial()
    perfiles = obtener_perfiles()
    return render_template("index.html", historial=historial, perfiles=perfiles)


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


@app.route("/api/historial/<int:id_calculo>", methods=["DELETE"])
def api_eliminar_calculo(id_calculo: int):
    exito = eliminar_calculo(id_calculo)
    if exito:
        return jsonify({"success": True, "historial": obtener_historial()})
    return jsonify({"error": "No se encontró el registro a eliminar."}), 404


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
        "Subtotal Base",
        "IVA Trasladado",
        "Retención IVA",
        "Retención ISR",
        "Total Neto",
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
    columnas_dinero = [4, 8, 9, 10, 11, 12]
    columnas_tasa = [5, 6, 7]

    for item in historial:
        fila = [
            item["fecha"],
            item["cliente_etiqueta"] or "Sin etiqueta",
            item["regimen"] or "Personalizado",
            float(item["monto_depositado"]),
            float(item["tasa_iva"]),
            float(item["ret_iva"]),
            float(item["ret_isr"]),
            float(item["subtotal"]),
            float(item["iva_trasladado"]),
            float(item["retencion_iva"]),
            float(item["retencion_isr"]),
            float(item["neto_resultante"]),
        ]
        ws.append(fila)
        row_num = ws.max_row
        for c_idx in columnas_dinero:
            ws.cell(row=row_num, column=c_idx).number_format = format_moneda
        for c_idx in columnas_tasa:
            ws.cell(row=row_num, column=c_idx).number_format = format_porcentaje

    # Ajuste automático del ancho de columnas
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 4, 13)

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
            "Subtotal Base",
            "IVA Trasladado",
            "Retención IVA",
            "Retención ISR",
            "Total Neto",
        ]
    )

    for item in historial:
        writer.writerow(
            [
                item["fecha"],
                item["cliente_etiqueta"] or "Sin etiqueta",
                item["regimen"] or "Personalizado",
                f"{float(item['monto_depositado']):.2f}",
                f"{float(item['tasa_iva']):.4f}",
                f"{float(item['ret_iva']):.4f}",
                f"{float(item['ret_isr']):.4f}",
                f"{float(item['subtotal']):.2f}",
                f"{float(item['iva_trasladado']):.2f}",
                f"{float(item['retencion_iva']):.2f}",
                f"{float(item['retencion_isr']):.2f}",
                f"{float(item['neto_resultante']):.2f}",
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
