# Cobertura cambiaria: series diarias 2015–2025

## Ejecutar en PowerShell

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe 01_extraccion_api.py
.\.venv\Scripts\python.exe 02_scraping_web.py
.\.venv\Scripts\python.exe 03_limpieza_datos.py
.\.venv\Scripts\python.exe 04_analisis.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las fechas del estudio (2015-01-01 a 2025-12-31), el inicio de pre-muestra diaria (2014-10-01), el plazo, la base y la ventana de volatilidad están en `config.json`. `saldo_forwards` se fija como saldo neto oficial PN09550TM. Si se cambia la configuración, se repiten los cuatro pasos. Los pasos 1 y 2 guardan las respuestas originales y su URL, fecha UTC, tamaño y SHA-256 en `datos_crudos/`.

## Fuentes y variables

| Variable | Fuente y frecuencia | Unidad | Tratamiento |
|---|---|---|---|
| `tc_spot` | BCRP [PD04638PD](https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/resultados/PD04638PD/html), diaria | S/ por USD | Observada, venta interbancaria |
| `tasa_mn` | BCRP [PD04692MD](https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/resultados/PD04692MD/html), diaria | % anual | Observada, interbancaria S/ |
| `tasa_me` | BCRP [PD04693MD](https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/resultados/PD04693MD/html), diaria | % anual | Observada, interbancaria USD |
| `saldo_compras` | BCRP [PN09544TM](https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/PN09544TM/html), mensual | millones USD | Saldo observado de compras con el público |
| `saldo_ventas` | BCRP [PN09547TM](https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/PN09547TM/html), mensual | millones USD | Saldo observado de ventas con el público |
| `posicion_neta_forwards` | BCRP [PN09550TM](https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/PN09550TM/html), mensual | millones USD | Saldo neto oficial con el público |
| `saldo_bruto_calculado` | Compras + ventas | millones USD | Agregación calculada, no serie oficial independiente |
| `tc_forward_teorico` | Spot y tasas de la fecha | S/ por USD | Estimación, no cotización observada |
| `punto_swap_teorico` | Forward teórico − spot | S/ por USD | Estimación |
| `volatilidad_spot` | Retornos del spot | % anualizada | Estimación retrospectiva |

Los nombres oficiales de las tres series diarias se conservan en `datos_crudos/paso01.json`. Las series del portal de saldos distinguen compras, ventas y neto; son saldos, no flujos. La tabla HTML se conserva intacta en `datos_crudos/bcrp_saldos_pagina_original.html`. El scraping no usa la API como segunda vía.

## Alineación del saldo neto

La base diaria `datos_procesados/datos_procesados_2024200502H.csv` contiene solo fechas con spot válido entre 2015 y 2025. El paso 1 descarga spot desde octubre de 2014 para iniciar los retornos y la volatilidad; el paso 2 descarga saldos desde enero de 2014 para incluir diciembre de 2014. Las filas de pre-muestra permanecen en los datos crudos y no entran en las estadísticas ni los gráficos.

Para cada saldo neto mensual, `periodo_referencia` identifica su mes. La `fecha_disponibilidad_supuesta_saldo` es el primer día del mes siguiente. Cada fecha diaria recibe el saldo más reciente con disponibilidad supuesta anterior o igual a esa fecha, equivalente a `merge_asof(direction="backward")`. Si falta un mes, se conserva el último saldo disponible y `antiguedad_meses_saldo` indica cuántos meses han pasado; `saldo_t1_exacto` distingue el rezago exacto del arrastre más antiguo. No se usa `bfill`, interpolación ni desplazamiento de filas diarias. Los valores negativos se conservan.

“Los saldos mensuales se incorporan a la matriz diaria con rezago de un mes calendario y arrastre hacia adelante. Se supone que el saldo del mes anterior está disponible desde el inicio del mes siguiente. Esta regla evita utilizar el saldo del mes corriente, pero, al no contar con fechas históricas de publicación ni versiones originales de cada dato, no garantiza la ausencia total de sesgo por información futura o revisiones posteriores.”

La fecha supuesta no se presenta como fecha histórica de publicación verificada. La tabla descargada hoy podría contener revisiones posteriores.

## Cálculos al cierre

`F = S × [1 + (i_MN/100) × (plazo/base)] / [1 + (i_ME/100) × (plazo/base)]`, con plazo configurable 30, 60 o 90 días y base 360 o 365. Las tasas interbancarias son proxies; no se ha verificado que sean curvas al plazo ni que su convención efectiva/nominal respalde exactamente esta extrapolación simple. El forward es solo teórico.

`punto_swap_teorico = F − S`, en S/ por USD. La volatilidad usa `ln(S_t/S_{t-1})` entre cotizaciones spot consecutivas disponibles, desviación estándar muestral (`ddof=1`) de los últimos 21 retornos por defecto, multiplicada por `sqrt(252) × 100`. Los huecos entre cotizaciones no se rellenan. La ventana se inicializa con 2014 y puede dar valor en la primera fila válida de 2015. Los cálculos incluyen el cierre de la fecha de la fila. Una decisión antes del cierre debe usar la fila anterior disponible.

El paso 4 calcula descriptivos, un modelo exploratorio mecánico y una efectividad de cobertura **teórica** de un importador hipotético de 1 USD. Los vencimientos y las valoraciones posteriores al 31 de diciembre de 2025 se excluyen. Ninguno mide la cobertura real de una empresa. Los PNG y el PDF están en `salidas/`; el gráfico de saldos usa solo los 132 meses de 2015 a 2025. Repetir un saldo mensual en varios días no crea observaciones mensuales independientes.

El informe `datos_procesados/calidad.json` registra filas, fechas, ausentes, duplicados, disponibilidad, linaje y limitaciones. Consulte `DICCIONARIO_VARIABLES.md` y `VALIDACION.md`.
