from decimal import Decimal, ROUND_HALF_UP

DOS_DECIMALES = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def _calcular_con_subtotal(
    subtotal: Decimal, tasa_iva: Decimal, ret_iva: Decimal, ret_isr: Decimal
) -> dict:
    iva_trasladado = redondear(subtotal * tasa_iva)
    retencion_iva = redondear(subtotal * ret_iva)
    retencion_isr = redondear(subtotal * ret_isr)
    neto = subtotal + iva_trasladado - retencion_iva - retencion_isr
    return {
        "subtotal": subtotal,
        "iva_trasladado": iva_trasladado,
        "retencion_iva": retencion_iva,
        "retencion_isr": retencion_isr,
        "neto_resultante": neto,
    }


def piramidar_factura(
    monto_depositado: str | float | Decimal,
    tasa_iva: str | float | Decimal,
    ret_iva: str | float | Decimal,
    ret_isr: str | float | Decimal,
) -> dict:
    deposito = redondear(Decimal(str(monto_depositado)))
    t_iva = Decimal(str(tasa_iva)) / Decimal("100")
    r_iva = Decimal(str(ret_iva)) / Decimal("100")
    r_isr = Decimal(str(ret_isr)) / Decimal("100")

    factor = Decimal("1") + t_iva - r_iva - r_isr
    if factor <= Decimal("0"):
        raise ValueError("El factor fiscal resultante debe ser mayor a cero.")

    subtotal_base = redondear(deposito / factor)
    mejor_resultado = _calcular_con_subtotal(subtotal_base, t_iva, r_iva, r_isr)
    ajuste_aplicado = False

    if mejor_resultado["neto_resultante"] != deposito:
        for delta in (Decimal("0.01"), Decimal("-0.01")):
            candidato = _calcular_con_subtotal(
                subtotal_base + delta, t_iva, r_iva, r_isr
            )
            if candidato["neto_resultante"] == deposito:
                mejor_resultado = candidato
                ajuste_aplicado = True
                break

    diferencia = deposito - mejor_resultado["neto_resultante"]
    mejor_resultado["diferencia_centavos"] = diferencia
    mejor_resultado["ajuste_aplicado"] = ajuste_aplicado
    return mejor_resultado