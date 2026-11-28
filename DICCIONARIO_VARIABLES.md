# Diccionario de variables y linaje

| Campo | Frecuencia | Unidad | Origen |
|---|---|---|---|
| fecha | Diaria | fecha ISO | Calendario de cotizaciones spot válidas BCRP |
| tc_spot | Diaria | S/ por USD | Serie oficial PD04638PD, venta interbancaria |
| tasa_mn | Diaria | % anual | Serie oficial PD04692MD, interbancaria en soles |
| tasa_me | Diaria | % anual | Serie oficial PD04693MD, interbancaria en dólares |
| saldo_forwards | Diaria, saldo mensual arrastrado | millones USD | **Saldo neto oficial PN09550TM**, con rezago supuesto de un mes calendario; conserva negativos |
| tc_forward_teorico | Diaria | S/ por USD | Paridad simple con spot y tasas proxy |
| punto_swap_teorico | Diaria | S/ por USD | Forward teórico menos spot |
| volatilidad_spot | Diaria | % anualizada | Desviación muestral móvil de 21 log retornos × sqrt(252) × 100 |
| periodo_referencia_saldo | Mensual | fecha ISO fin de mes | Mes del saldo publicado |
| fecha_disponibilidad_supuesta_saldo | Por evento | fecha ISO | Primer día del mes posterior al periodo de referencia; supuesto metodológico |
| antiguedad_meses_saldo | Diaria | meses calendario | Diferencia entre mes de la fila y mes de referencia del último saldo disponible |
| saldo_t1_exacto | Diaria | booleano | Verdadero si el saldo corresponde exactamente al mes t-1 |
| origen_saldo | Diaria | texto | PN09550TM bajo rezago mensual t-1 supuesto |
| retorno_log_diario | Diaria | log razón | Spot actual frente al anterior disponible |
| n_retornos_ventana | Diaria | conteo | Tamaño efectivo de la ventana retrospectiva |

En el archivo mensual crudo, `saldo_compras` (PN09544TM), `saldo_ventas` (PN09547TM) y `posicion_neta_forwards` (PN09550TM) son columnas oficiales. `saldo_bruto_calculado` es compras más ventas y no una serie cruda independiente. La decisión definitiva es que `saldo_forwards` procede **exclusivamente de `posicion_neta_forwards`**. Las otras columnas se conservan solo como auxiliares de trazabilidad.

“Los saldos mensuales se incorporan a la matriz diaria con rezago de un mes calendario y arrastre hacia adelante. Se supone que el saldo del mes anterior está disponible desde el inicio del mes siguiente. Esta regla evita utilizar el saldo del mes corriente, pero, al no contar con fechas históricas de publicación ni versiones originales de cada dato, no garantiza la ausencia total de sesgo por información futura o revisiones posteriores.”

Las tasas interbancarias no son tasas forward a plazo. La definición efectiva o nominal y su compatibilidad exacta con interés simple no se establecieron en las páginas de series consultadas; la fórmula debe interpretarse como aproximación teórica.
