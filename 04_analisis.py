"""Paso 4: análisis diario, saldos mensuales y gráficos actualizados."""
import json
import statistics
from datetime import date, datetime, timedelta, timezone
from comun import ROOT, config, ejecutar, guardar_csv, guardar_json, leer_csv, numero, efectividad


def descriptivos(rows, variables, frecuencia):
    result = []
    for key in variables:
        values = [numero(r.get(key, '')) for r in rows]
        values = [v for v in values if v is not None]
        result.append({'variable': key, 'frecuencia': frecuencia, 'n': len(values),
            'media': statistics.mean(values) if values else None,
            'desviacion': statistics.stdev(values) if len(values) > 1 else None,
            'minimo': min(values) if values else None, 'maximo': max(values) if values else None})
    return result


def main():
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages
    except ImportError as error:
        raise RuntimeError('Instale dependencias: python -m pip install -r requirements.txt') from error
    c = config()
    quality = json.loads((ROOT / 'datos_procesados/calidad.json').read_text(encoding='utf-8'))
    if quality['config'] != c:
        raise ValueError('Configuración modificada: repita pasos 1 a 3')
    rows = leer_csv(ROOT / 'datos_procesados/datos_procesados_2024200502H.csv')
    monthly = leer_csv(ROOT / 'datos_procesados/saldos_mensuales_limpios.csv')
    if any(not c['inicio'] <= r['fecha'] <= c['fin'] for r in rows):
        raise ValueError('La base diaria contiene fechas fuera del periodo solicitado')
    if any(not c['inicio'][:7] <= r['periodo_referencia'][:7] <= c['fin'][:7] for r in monthly):
        raise ValueError('La tabla mensual contiene meses fuera del periodo solicitado')
    daily_vars = ['tc_spot', 'tasa_mn', 'tasa_me', 'tc_forward_teorico', 'volatilidad_spot']
    monthly_vars = ['posicion_neta_forwards']
    summary = (descriptivos(rows, daily_vars, 'diaria')
               + descriptivos(rows, ['saldo_forwards'], 'mensual_t1_en_dias')
               + descriptivos(monthly, monthly_vars, 'mensual'))
    output = ROOT / 'salidas'
    output.mkdir(exist_ok=True)
    guardar_csv(output / 'estadisticas_descriptivas.csv', summary)

    pairs = [(numero(r['tasa_mn'])-numero(r['tasa_me']),
              100*(numero(r['tc_forward_teorico'])/numero(r['tc_spot'])-1))
             for r in rows if all(numero(r[k]) is not None for k in
                                  ('tasa_mn','tasa_me','tc_forward_teorico','tc_spot'))]
    pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
    model = {'frecuencia': 'diaria', 'nota': 'Relación mecánica entre diferencial y prima TEÓRICA; no evidencia empírica ni causal.'}
    if len(pairs) > 2:
        xs, ys = zip(*pairs)
        if statistics.variance(xs) > 0:
            slope, intercept = statistics.linear_regression(xs, ys)
            model.update({'n': len(xs), 'pendiente': slope, 'intercepto': intercept})
    guardar_json(output / 'modelo_exploratorio.json', model)

    spot = {date.fromisoformat(r['fecha']): numero(r['tc_spot']) for r in rows if numero(r['tc_spot']) is not None}
    daily_map = {date.fromisoformat(r['fecha']): r for r in rows}
    dates = sorted(spot)
    operations = []
    previous_end = None
    excluded_maturity = 0
    excluded_valuation = 0
    end_study = date.fromisoformat(c['fin'])
    for start in sorted(daily_map):
        if previous_end and start < previous_end:
            continue
        r = daily_map[start]
        fwd = numero(r['tc_forward_teorico'])
        if fwd is None or start not in spot:
            continue
        maturity = start + timedelta(days=c['plazo_dias'])
        if maturity > end_study:
            excluded_maturity += 1
            continue
        candidates = [d for d in dates if maturity <= d <= maturity + timedelta(days=7)]
        if not candidates:
            excluded_valuation += 1
            continue
        end = candidates[0]
        s = spot[start]
        operations.append({'fecha_inicio': str(start), 'vencimiento_contractual': str(maturity),
            'fecha_spot_final': str(end), 'spot_inicial': s, 'spot_final': spot[end],
            'forward_teorico': fwd, 'variacion_sin_cobertura': spot[end] - s,
            'variacion_con_cobertura_teorica': fwd - s, 'pago_derivado_teorico': spot[end] - fwd})
        previous_end = end
    fields = ['fecha_inicio', 'vencimiento_contractual', 'fecha_spot_final', 'spot_inicial', 'spot_final',
              'forward_teorico', 'variacion_sin_cobertura', 'variacion_con_cobertura_teorica', 'pago_derivado_teorico']
    guardar_csv(output / 'operaciones_escenario_teorico.csv', operations, fields)
    metrics = {'frecuencia': 'contratos iniciados con cotización diaria; contratos no superpuestos',
        'escenario': 'TEÓRICO: importador, 1 USD, hedge 100%, tasas interbancarias proxy, sin costos',
        'n_operaciones': len(operations), 'formula': 'HE = 1 - Var(F_t - S_t) / Var(S_T - S_t)',
        'excluidas_vencimiento_fuera_periodo':excluded_maturity,
        'excluidas_sin_valoracion_dentro_periodo':excluded_valuation,
        'advertencia': 'No mide efectividad real de una empresa. No usa saldos agregados como cotizaciones. No certifica efectividad contable.',
        'HE_teorica': None}
    try:
        metrics['HE_teorica'] = efectividad([r['variacion_sin_cobertura'] for r in operations],
            [r['variacion_con_cobertura_teorica'] for r in operations])
    except ValueError as error:
        metrics['motivo_sin_HE'] = str(error)
    guardar_json(output / 'efectividad_teorica.json', metrics)

    dates_daily = [date.fromisoformat(r['fecha']) for r in rows]
    with PdfPages(output / 'reporte_graficos.pdf') as pdf:
        for keys, title, ylabel, filename, chart_rows, xdates in [
            (['tc_spot', 'tc_forward_teorico'], 'Spot y forward TEÓRICO diario (proxy)', 'S/ por USD', '01_tipo_cambio', rows, dates_daily),
            (['tasa_mn', 'tasa_me'], 'Tasas interbancarias diarias', '% anual', '02_tasas', rows, dates_daily),
            (['volatilidad_spot'], 'Volatilidad realizada móvil de 21 retornos', '% anualizada', '03_volatilidad', rows, dates_daily),
            (['posicion_neta_forwards'], 'Saldo neto oficial de forwards con el público (PN09550TM)', 'Millones USD', '04_saldos', monthly, [date.fromisoformat(r['periodo_referencia']) for r in monthly])]:
            fig, ax = plt.subplots(figsize=(10, 5))
            for key in keys:
                ax.plot(xdates, [numero(r.get(key, '')) if numero(r.get(key, '')) is not None else float('nan') for r in chart_rows], label=key)
            ax.set(title=title, ylabel=ylabel, xlabel='Fecha')
            ax.set_xlim(date.fromisoformat(c['inicio']), date.fromisoformat(c['fin']))
            ax.grid(alpha=.25); ax.legend(); fig.tight_layout()
            fig.savefig(output / f'{filename}.png', dpi=160); pdf.savefig(fig); plt.close(fig)
        fig, ax = plt.subplots(figsize=(11.7, 8.3)); ax.axis('off')
        table_data = [[r['variable'], r['frecuencia'], r['n']] + ['—' if r[k] is None else f"{r[k]:.4f}" for k in ('media', 'desviacion', 'minimo', 'maximo')] for r in summary]
        table = ax.table(cellText=table_data, colLabels=['Variable', 'Frecuencia', 'N', 'Media', 'Desv.', 'Mín.', 'Máx.'], loc='center', colWidths=[.22, .13, .06, .14, .14, .14, .14])
        table.auto_set_font_size(False); table.set_fontsize(8); table.scale(1, 1.6)
        ax.set_title('Estadísticas descriptivas por frecuencia — BCRP y variables derivadas')
        pdf.savefig(fig, bbox_inches='tight'); fig.savefig(output / '05_tabla_descriptivos.png', dpi=160, bbox_inches='tight'); plt.close(fig)
    quality['operaciones_excluidas_vencimiento_fuera_periodo']=excluded_maturity
    quality['operaciones_excluidas_sin_valoracion_dentro_periodo']=excluded_valuation
    quality['ejecuciones']['04']={'fecha_utc':datetime.now(timezone.utc).isoformat(),
                                 'resultado':'correcto'}
    guardar_json(ROOT/'datos_procesados/calidad.json',quality)
    print(f"Paso 4 listo: {len(rows)} observaciones diarias, {len(monthly)} meses de saldos. PNG y PDF actualizados en salidas/.")


if __name__ == '__main__':
    ejecutar(main)
