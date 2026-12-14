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


def _calcular_extendido_con_subtotal(
    subtotal: Decimal,
    tipo_descuento: str,
    valor_descuento: Decimal,
    r_ieps: Decimal,
    r_iva: Decimal,
    r_ret_iva: Decimal,
    r_ret_isr: Decimal,
    r_cedular: Decimal,
) -> dict:
    if tipo_descuento == "ninguno":
        descuento = Decimal("0.00")
    elif tipo_descuento == "monto":
        descuento = redondear(valor_descuento)
    else:  # "porcentaje"
        descuento = redondear(subtotal * (valor_descuento / Decimal("100")))

    base_gravable = redondear(subtotal - descuento)
    ieps = redondear(base_gravable * r_ieps)
    iva = redondear((base_gravable + ieps) * r_iva)
    ret_iva = redondear(base_gravable * r_ret_iva)
    ret_isr = redondear(base_gravable * r_ret_isr)
    ret_cedular = redondear(base_gravable * r_cedular)
    total_neto = base_gravable + ieps + iva - ret_iva - ret_isr - ret_cedular

    return {
        "subtotal": subtotal,
        "descuento": descuento,
        "base_gravable": base_gravable,
        "ieps": ieps,
        "iva": iva,
        "ret_iva": ret_iva,
        "ret_isr": ret_isr,
        "ret_cedular": ret_cedular,
        "total_neto": total_neto,
    }


def piramidar_factura_extendida(
    deposito_neto: str | float | Decimal,
    tipo_descuento: str = "ninguno",
    valor_descuento: str | float | Decimal = Decimal("0"),
    tasa_ieps: str | float | Decimal = Decimal("0"),
    tasa_iva: str | float | Decimal = Decimal("16"),
    tasa_ret_iva: str | float | Decimal = Decimal("0"),
    tasa_ret_isr: str | float | Decimal = Decimal("0"),
    tasa_cedular: str | float | Decimal = Decimal("0"),
) -> dict:
    """Piramida una factura CFDI 4.0 con descuentos, IEPS en cascada y retención cedular."""
    deposito = redondear(Decimal(str(deposito_neto)))
    if deposito <= Decimal("0"):
        raise ValueError("El depósito neto debe ser mayor a cero.")

    tipo_desc = (tipo_descuento or "ninguno").strip().lower()
    if tipo_desc not in ("ninguno", "monto", "porcentaje"):
        raise ValueError(
            "El tipo de descuento debe ser 'ninguno', 'monto' o 'porcentaje'."
        )

    val_desc = Decimal(str(valor_descuento))
    if val_desc < Decimal("0"):
        raise ValueError("El valor del descuento no puede ser negativo.")
    if tipo_desc == "porcentaje" and val_desc >= Decimal("100"):
        raise ValueError("El descuento porcentual debe ser menor al 100%.")

    p_ieps = Decimal(str(tasa_ieps))
    p_iva = Decimal(str(tasa_iva))
    p_ret_iva = Decimal(str(tasa_ret_iva))
    p_ret_isr = Decimal(str(tasa_ret_isr))
    p_cedular = Decimal(str(tasa_cedular))

    if any(p < Decimal("0") for p in (p_ieps, p_iva, p_ret_iva, p_ret_isr, p_cedular)):
        raise ValueError("Las tasas porcentuales no pueden ser negativas.")

    r_ieps = p_ieps / Decimal("100")
    r_iva = p_iva / Decimal("100")
    r_ret_iva = p_ret_iva / Decimal("100")
    r_ret_isr = p_ret_isr / Decimal("100")
    r_cedular = p_cedular / Decimal("100")

    factor_neto = (
        (Decimal("1") + r_ieps) * (Decimal("1") + r_iva)
        - r_ret_iva
        - r_ret_isr
        - r_cedular
    )
    if factor_neto <= Decimal("0"):
        raise ValueError("El factor fiscal resultante debe ser mayor a cero.")

    base_estimada = deposito / factor_neto
    if tipo_desc == "ninguno":
        subtotal_inicial = redondear(base_estimada)
    elif tipo_desc == "monto":
        subtotal_inicial = redondear(base_estimada + redondear(val_desc))
    else:  # "porcentaje"
        factor_desc = Decimal("1") - (val_desc / Decimal("100"))
        subtotal_inicial = redondear(base_estimada / factor_desc)

    mejor_resultado = _calcular_extendido_con_subtotal(
        subtotal_inicial,
        tipo_desc,
        val_desc,
        r_ieps,
        r_iva,
        r_ret_iva,
        r_ret_isr,
        r_cedular,
    )
    ajuste_aplicado = False

    if mejor_resultado["total_neto"] != deposito:
        for delta in (
            Decimal("0.01"),
            Decimal("-0.01"),
            Decimal("0.02"),
            Decimal("-0.02"),
        ):
            candidato_sub = subtotal_inicial + delta
            if candidato_sub <= Decimal("0"):
                continue
            candidato = _calcular_extendido_con_subtotal(
                candidato_sub,
                tipo_desc,
                val_desc,
                r_ieps,
                r_iva,
                r_ret_iva,
                r_ret_isr,
                r_cedular,
            )
            if candidato["base_gravable"] < Decimal("0"):
                continue
            if candidato["total_neto"] == deposito:
                mejor_resultado = candidato
                ajuste_aplicado = True
                break

    mejor_resultado["ajuste_aplicado"] = ajuste_aplicado
    mejor_resultado["cuadre_exacto"] = mejor_resultado["total_neto"] == deposito
    return mejor_resultado
