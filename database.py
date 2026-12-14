import os
import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piracalc.db")


def obtener_conexion() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_db() -> None:
    """Crea las tablas historial_calculos y perfiles_fiscales si no existen."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS historial_calculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cliente_etiqueta TEXT,
                regimen TEXT,
                monto_depositado REAL,
                tasa_iva REAL,
                ret_iva REAL,
                ret_isr REAL,
                subtotal REAL,
                iva_trasladado REAL,
                retencion_iva REAL,
                retencion_isr REAL,
                neto_resultante REAL,
                ajuste_aplicado INTEGER DEFAULT 0
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS perfiles_fiscales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL,
                tasa_iva TEXT NOT NULL,
                ret_iva TEXT NOT NULL,
                ret_isr TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rfc TEXT NOT NULL,
                razon_social TEXT NOT NULL,
                regimen_fiscal TEXT DEFAULT 'RESICO',
                uso_cfdi TEXT DEFAULT 'G03 - Gastos en general',
                tasa_iva REAL DEFAULT 16.0,
                tasa_ieps REAL DEFAULT 0.0,
                tasa_ret_iva REAL DEFAULT 0.0,
                tasa_ret_isr REAL DEFAULT 1.25,
                tasa_cedular REAL DEFAULT 0.0,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


init_db = inicializar_db


def guardar_calculo(
    cliente_etiqueta: str,
    regimen: str,
    monto_depositado: float | str,
    tasa_iva: float | str,
    ret_iva: float | str,
    ret_isr: float | str,
    subtotal: float | str,
    iva_trasladado: float | str,
    retencion_iva: float | str,
    retencion_isr: float | str,
    neto_resultante: float | str,
    ajuste_aplicado: bool | int,
) -> int:
    """Inserta un cálculo en historial_calculos y retorna el ID insertado."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO historial_calculos (
                cliente_etiqueta,
                regimen,
                monto_depositado,
                tasa_iva,
                ret_iva,
                ret_isr,
                subtotal,
                iva_trasladado,
                retencion_iva,
                retencion_isr,
                neto_resultante,
                ajuste_aplicado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cliente_etiqueta,
                regimen,
                float(monto_depositado),
                float(tasa_iva),
                float(ret_iva),
                float(ret_isr),
                float(subtotal),
                float(iva_trasladado),
                float(retencion_iva),
                float(retencion_isr),
                float(neto_resultante),
                1 if ajuste_aplicado else 0,
            ),
        )
        conn.commit()
        return cursor.lastrowid


def obtener_historial() -> List[Dict[str, Any]]:
    """Obtiene todos los registros del historial ordenados del más reciente al más antiguo."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                id,
                fecha,
                cliente_etiqueta,
                regimen,
                monto_depositado,
                tasa_iva,
                ret_iva,
                ret_isr,
                subtotal,
                iva_trasladado,
                retencion_iva,
                retencion_isr,
                neto_resultante,
                ajuste_aplicado
            FROM historial_calculos
            ORDER BY id DESC
            """
        )
        filas = cursor.fetchall()
        historial = []
        for fila in filas:
            historial.append(
                {
                    "id": fila["id"],
                    "fecha": fila["fecha"],
                    "cliente_etiqueta": fila["cliente_etiqueta"],
                    "regimen": fila["regimen"],
                    "monto_depositado": fila["monto_depositado"],
                    "tasa_iva": fila["tasa_iva"],
                    "ret_iva": fila["ret_iva"],
                    "ret_isr": fila["ret_isr"],
                    "subtotal": fila["subtotal"],
                    "iva_trasladado": fila["iva_trasladado"],
                    "retencion_iva": fila["retencion_iva"],
                    "retencion_isr": fila["retencion_isr"],
                    "neto_resultante": fila["neto_resultante"],
                    "ajuste_aplicado": bool(fila["ajuste_aplicado"]),
                }
            )
        return historial


def eliminar_calculo(id_calculo: int) -> bool:
    """Elimina un cálculo por su ID. Retorna True si se eliminó algún registro."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM historial_calculos WHERE id = ?", (id_calculo,))
        conn.commit()
        return cursor.rowcount > 0


def guardar_perfil(
    nombre: str, tasa_iva: str, ret_iva: str, ret_isr: str
) -> int:
    """Guarda una plantilla de perfil fiscal con tasas personalizadas."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO perfiles_fiscales (nombre, tasa_iva, ret_iva, ret_isr)
            VALUES (?, ?, ?, ?)
            """,
            (
                str(nombre).strip(),
                str(tasa_iva).strip(),
                str(ret_iva).strip(),
                str(ret_isr).strip(),
            ),
        )
        conn.commit()
        return cursor.lastrowid


def obtener_perfiles() -> List[Dict[str, Any]]:
    """Obtiene todos los perfiles fiscales registrados."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, nombre, tasa_iva, ret_iva, ret_isr
            FROM perfiles_fiscales
            ORDER BY id ASC
            """
        )
        filas = cursor.fetchall()
        return [
            {
                "id": fila["id"],
                "nombre": fila["nombre"],
                "tasa_iva": fila["tasa_iva"],
                "ret_iva": fila["ret_iva"],
                "ret_isr": fila["ret_isr"],
            }
            for fila in filas
        ]


def eliminar_perfil(id_perfil: int) -> bool:
    """Elimina un perfil fiscal por su ID. Retorna True si se eliminó algún registro."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM perfiles_fiscales WHERE id = ?", (id_perfil,))
        conn.commit()
        return cursor.rowcount > 0


def vaciar_historial() -> int:
    """Elimina todos los registros de historial_calculos sin borrar la tabla."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM historial_calculos")
        conn.commit()
        return cursor.rowcount


def guardar_cliente(
    rfc: str,
    razon_social: str,
    regimen_fiscal: str = "RESICO",
    uso_cfdi: str = "G03 - Gastos en general",
    tasa_iva: float | str = 16.0,
    tasa_ieps: float | str = 0.0,
    tasa_ret_iva: float | str = 0.0,
    tasa_ret_isr: float | str = 1.25,
    tasa_cedular: float | str = 0.0,
) -> int:
    """Inserta un cliente frecuente en SQLite y retorna su ID."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO clientes (
                rfc,
                razon_social,
                regimen_fiscal,
                uso_cfdi,
                tasa_iva,
                tasa_ieps,
                tasa_ret_iva,
                tasa_ret_isr,
                tasa_cedular
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "".join(str(rfc).split()).upper(),
                str(razon_social).strip(),
                str(regimen_fiscal).strip() or "RESICO",
                str(uso_cfdi).strip() or "G03 - Gastos en general",
                float(tasa_iva),
                float(tasa_ieps),
                float(tasa_ret_iva),
                float(tasa_ret_isr),
                float(tasa_cedular),
            ),
        )
        conn.commit()
        return cursor.lastrowid


def obtener_clientes() -> List[Dict[str, Any]]:
    """Obtiene todos los clientes ordenados alfabéticamente por razon_social."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                id,
                rfc,
                razon_social,
                regimen_fiscal,
                uso_cfdi,
                tasa_iva,
                tasa_ieps,
                tasa_ret_iva,
                tasa_ret_isr,
                tasa_cedular,
                fecha_registro
            FROM clientes
            ORDER BY razon_social COLLATE NOCASE ASC
            """
        )
        filas = cursor.fetchall()
        return [
            {
                "id": fila["id"],
                "rfc": fila["rfc"],
                "razon_social": fila["razon_social"],
                "regimen_fiscal": fila["regimen_fiscal"],
                "uso_cfdi": fila["uso_cfdi"],
                "tasa_iva": fila["tasa_iva"],
                "tasa_ieps": fila["tasa_ieps"],
                "tasa_ret_iva": fila["tasa_ret_iva"],
                "tasa_ret_isr": fila["tasa_ret_isr"],
                "tasa_cedular": fila["tasa_cedular"],
                "fecha_registro": fila["fecha_registro"],
            }
            for fila in filas
        ]


def obtener_cliente_por_id(cliente_id: int) -> Optional[Dict[str, Any]]:
    """Obtiene un cliente específico por su ID."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                id,
                rfc,
                razon_social,
                regimen_fiscal,
                uso_cfdi,
                tasa_iva,
                tasa_ieps,
                tasa_ret_iva,
                tasa_ret_isr,
                tasa_cedular,
                fecha_registro
            FROM clientes
            WHERE id = ?
            """,
            (cliente_id,),
        )
        fila = cursor.fetchone()
        if not fila:
            return None
        return {
            "id": fila["id"],
            "rfc": fila["rfc"],
            "razon_social": fila["razon_social"],
            "regimen_fiscal": fila["regimen_fiscal"],
            "uso_cfdi": fila["uso_cfdi"],
            "tasa_iva": fila["tasa_iva"],
            "tasa_ieps": fila["tasa_ieps"],
            "tasa_ret_iva": fila["tasa_ret_iva"],
            "tasa_ret_isr": fila["tasa_ret_isr"],
            "tasa_cedular": fila["tasa_cedular"],
            "fecha_registro": fila["fecha_registro"],
        }


def eliminar_cliente(cliente_id: int) -> bool:
    """Elimina un cliente específico por su ID."""
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
        conn.commit()
        return cursor.rowcount > 0


# Inicialización automática al importar el módulo
inicializar_db()
