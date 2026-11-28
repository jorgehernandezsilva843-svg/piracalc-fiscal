# PiraCalc: Sistema Web de Piramidación Fiscal y Desglose de Facturas (PF a PM)

Aplicación web desarrollada en Python y Flask que automatiza el cálculo inverso (piramidación) de facturas (CFDI) emitidas por Personas Físicas hacia Personas Morales en México, determinando con exactitud al centavo el subtotal gravable a partir de un depósito neto recibido.

---

## 1. Problema y Beneficiario
En la práctica contable diaria en México, cuando una Persona Física (bajo regímenes como Honorarios, Arrendamiento o RESICO) presta servicios o vende bienes a una Persona Moral y recibe primero el pago neto en su cuenta bancaria, el contador debe reconstruir la factura hacia atrás ("piramidar"). Este proceso implica calcular el subtotal base de modo que, al sumarle el IVA trasladado y restarle las retenciones aplicables de IVA e ISR, el resultado coincida exactamente con el depósito bancario.

Tradicionalmente, este cálculo se realiza mediante prueba y error ("tanteo" de cifras) en calculadoras o mediante hojas de cálculo estáticas que no contemplan variaciones dinámicas de tasas ni ajustes automáticos por redondeo a dos decimales. **PiraCalc** fue diseñado específicamente para **Elsa Silva Palacios (Contadora Pública)** y despachos contables independientes, eliminando el tiempo perdido en ajustes manuales y evitando diferencias de centavos al timbrar en el portal del SAT.

## 2. Solución y Funcionalidades Principales
**PiraCalc** ofrece un motor matemático configurable y una interfaz web responsiva enfocada en la agilidad operativa:
* **Motor de Piramidación Exacta:** Calcula el subtotal mediante la fórmula `Subtotal = Depósito / (1 + Tasa_IVA - Ret_IVA - Ret_ISR)` utilizando aritmética decimal exacta (`decimal.Decimal`) y redondeo estándar (`ROUND_HALF_UP`).
* **Autoajuste de Centavos:** Verifica automáticamente si la suma y resta de conceptos redondeados iguala al depósito bancario; de existir una desviación de ±$0.01, aplica una micro-iteración de corrección.
* **Catálogo de Regímenes y Tasas Editables:** Incluye perfiles preconfigurados (Honorarios/Arrendamiento 10% ISR, RESICO Servicios 1.25% ISR, RESICO Bienes 0% Ret. IVA, y tasas especiales como 1.50% ISR) con campos editables para adaptarse a cualquier escenario fiscal.
* **Perfiles Personalizados Guardados:** Permite al contador almacenar combinaciones frecuentes de tasas en base de datos para reutilizarlas con un clic.
* **Copiado Rápido al Portapapeles:** Botones individuales junto a cada concepto (Subtotal, IVA Trasladado, Retención IVA, Retención ISR) para pegar directamente en el facturador del SAT.
* **Historial y Exportación Auditable:** Persistencia en SQLite y descarga en formato Excel (`.xlsx`) con fórmulas dinámicas de comprobación y formato CSV.

## 3. Capturas de Pantalla
*(Nota: Las siguientes capturas muestran el sistema operando con datos ficticios de prueba).*

### Pantalla principal
![Pantalla principal - Estado inicial](docs/pantalla_principal_inicial.png)

![Pantalla principal - Cálculo y desglose CFDI](docs/pantalla_principal_calculo.jpg)

### Historial
![Historial de cálculos guardados](docs/historial_calculos.jpg)

![Historial - Exportación auditable a Excel](docs/historial_excel.jpg)

## 4. Tecnologías Utilizadas
* **Lenguaje Backend:** Python 3
* **Framework Web:** Flask 3.1
* **Base de Datos:** SQLite 3 (`sqlite3`)
* **Frontend:** HTML5, CSS3, Bootstrap 5 y JavaScript (Fetch API / Clipboard API)
* **Generación de Reportes:** `openpyxl` (Excel `.xlsx`) y módulo nativo `csv`
* **Pruebas Unitarias:** `unittest`

## 5. Instalación y Ejecución
1. Clonar el repositorio:
   `git clone https://github.com/jorgehernandezsilva843-svg/piracalc-fiscal.git`
   `cd piracalc-fiscal`
2. Crear y activar el entorno virtual:
   `python -m venv venv`
   En Windows: `venv\Scripts\activate`
   En Linux/macOS: `source venv/bin/activate`
3. Instalar dependencias:
   `pip install -r requirements.txt`
4. Ejecutar las pruebas unitarias del motor fiscal:
   `python test_motor.py`
5. Iniciar el servidor web:
   `python app.py`
6. Abrir en el navegador la dirección: `http://127.0.0.1:5000`

## 6. Uso del Sistema
1. Ingresar una etiqueta opcional de referencia (ejemplo: *"Honorarios Prueba Noviembre"*).
2. Seleccionar un **Régimen Fiscal** preconfigurado o un perfil guardado, o bien editar manualmente los porcentajes de IVA trasladado, Retención de IVA y Retención de ISR.
3. Escribir el **Monto Neto Depositado** (ejemplo: `10000.00`) y presionar **Calcular y Guardar en Historial**.
4. Utilizar los botones **Copiar** en el panel derecho para trasladar cada importe exacto, o descargar la memoria de cálculo completa desde el botón **Exportar Excel (.xlsx)**.

## 7. Estructura del Proyecto
* `app.py`: Servidor Flask, rutas API REST y exportación Excel/CSV.
* `motor_fiscal.py`: Lógica matemática de piramidación con `Decimal` y ajuste de centavos.
* `database.py`: Gestión de base de datos SQLite (historial y perfiles).
* `test_motor.py`: Suite de pruebas unitarias para distintos regímenes fiscales.
* `requirements.txt`: Dependencias del proyecto.
* `templates/index.html`: Interfaz web responsiva con Bootstrap 5.
* `docs/`: Capturas de pantalla de demostración.

## 8. Decisiones de Diseño
* **Uso de `Decimal` frente a `float`:** En Python, los números de punto flotante binario introducen imprecisiones en centavos al redondear impuestos. Se eligió `decimal.Decimal` con `ROUND_HALF_UP` para replicar exactamente el criterio aritmético del SAT.
* **SQLite local sin servidor externo:** Se optó por SQLite para garantizar que la contadora pueda ejecutar la aplicación de forma portátil y rápida sin requerir configuraciones complejas de servidores de bases de datos.
* **Fórmulas nativas en Excel:** Al exportar el historial a `.xlsx`, se decidió inyectar fórmulas reales de Excel (`=ROUND(...)`) en lugar de valores estáticos para que el contador pueda auditar dinámicamente cada cálculo.

## 9. Uso de Inteligencia Artificial
Durante el desarrollo de este proyecto se emplearon herramientas de inteligencia artificial (**Gemini** y **Google Antigravity**) como asistentes de apoyo técnico para:
* Estructurar la arquitectura modular del proyecto (separación entre motor matemático, capa de datos y vistas).
* Generar la estructura base de la interfaz responsiva en Bootstrap 5 y las peticiones asíncronas `fetch` en JavaScript.
* Depurar errores de entorno virtual en Windows y redactar casos de prueba unitaria.

Toda la lógica fiscal fue validada matemáticamente con la beneficiaria y probada paso a paso por el autor.

## 10. Estado Actual y Trabajo Futuro
* **Estado actual:** Prototipo funcional completo cumpliendo los niveles *Mínimo* y *Esperado* (motor exacto, interfaz web, SQLite, perfiles personalizados y exportación a Excel con fórmulas).
* **Trabajo futuro:** Implementar carga masiva de estados de cuenta en Excel para piramidar múltiples depósitos en lote y lectura automática de comprobantes CFDI en formato XML.

## 11. Autor
* **Jorge Emilio Hernández Silva** — Ingeniería en Sistemas Computacionales, Instituto Tecnológico de Ciudad Madero (TecNM).