from flask import Flask, jsonify, request
from motor_fiscal import piramidar_factura

app = Flask(__name__)


@app.route("/")
def inicio():
    return "<h1>PiraCalc API activa</h1><p>Motor fiscal listo para Semana 2.</p>"


@app.route("/api/calcular", methods=["POST"])
def calcular():
    datos = request.get_json()
    resultado = piramidar_factura(
        monto_depositado=datos["monto_depositado"],
        tasa_iva=datos.get("tasa_iva", "16"),
        ret_iva=datos.get("ret_iva", "10.6667"),
        ret_isr=datos.get("ret_isr", "10"),
    )
    return jsonify({k: str(v) for k, v in resultado.items()})


if __name__ == "__main__":
    app.run(debug=True)