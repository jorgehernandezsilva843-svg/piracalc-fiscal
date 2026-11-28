from flask import Flask, jsonify, render_template, request
from motor_fiscal import piramidar_factura
from database import guardar_calculo, obtener_historial, eliminar_calculo

app = Flask(__name__)


@app.route("/")
def inicio():
    historial = obtener_historial()
    return render_template("index.html", historial=historial)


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


if __name__ == "__main__":
    app.run(debug=True)
