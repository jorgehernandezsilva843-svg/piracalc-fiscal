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
        conn.commit()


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


# Inicialización automática al importar el módulo
inicializar_db()
