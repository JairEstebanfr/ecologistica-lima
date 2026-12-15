"""Reporte PDF de sostenibilidad (RF-06).

Contenido: resumen de emisiones de CO2 por ruta (ISO 14083), costo del ciclo de vida de la flota
(combustible + mantenimiento + depreciación + seguros + conductores), ahorro en créditos de
carbono y avance hacia la meta de cero carbono neto. Los supuestos están en app/config.py.
"""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import config as cfg

VERDE = colors.HexColor("#1b5e20")
VERDE_CLARO = colors.HexColor("#e8f5e9")


def _soles(x: float) -> str:
    return f"S/ {x:,.2f}"


def _num(x: float, dec: int = 1) -> str:
    return f"{x:,.{dec}f}"


def calcular_ciclo_vida(resultado: dict) -> dict:
    """Costo del ciclo de vida de la flota usada en el plan, prorrateado al día de reparto."""
    dep = seg = 0.0
    for ruta in resultado["rutas"]:
        valor = cfg.VALOR_VEHICULO.get(ruta["vehiculo"]["tipo"], cfg.VALOR_VEHICULO["camioneta"])
        dep += valor * cfg.DEPRECIACION_ANUAL / cfg.DIAS_LABORABLES_ANIO
        seg += valor * cfg.SEGURO_ANUAL_PCT_VALOR / cfg.DIAS_LABORABLES_ANIO
    r = resultado["resumen"]
    total = (r["costo_combustible"] + r["costo_mantenimiento"] + r["costo_conductores"] + dep + seg)
    return {"combustible": r["costo_combustible"], "mantenimiento": r["costo_mantenimiento"],
            "conductores": r["costo_conductores"], "depreciacion": round(dep, 2),
            "seguros": round(seg, 2), "total_dia": round(total, 2)}


def calcular_carbono(resultado: dict) -> dict:
    """Créditos de carbono y proyección frente a la meta de cero carbono neto."""
    r, c = resultado["resumen"], resultado["comparacion_secuencial"]
    precio = cfg.PRECIO_CREDITO_CARBONO_TON
    co2_mes_ton = r["co2_kg"] * cfg.DIAS_LABORABLES_MES / 1000
    co2_anio_ton = co2_mes_ton * 12
    return {
        "ahorro_ton_dia": c["ahorro_co2_kg"] / 1000,
        "ahorro_creditos_soles": c["ahorro_co2_kg"] / 1000 * precio,
        "costo_compensar_dia": r["co2_kg"] / 1000 * precio,
        "co2_mes_ton": co2_mes_ton,
        "co2_anio_ton": co2_anio_ton,
        "pct_vs_base": 100 * co2_mes_ton / cfg.LINEA_BASE_CO2_TON_MES,
        "arboles_anio": co2_anio_ton * 1000 / cfg.KG_CO2_POR_ARBOL_ANIO,
    }


def _tabla(filas, anchos, encabezado=True, alinear_derecha=()):
    t = Table(filas, colWidths=anchos, repeatRows=1 if encabezado else 0)
    estilo = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9e9e9e")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VERDE_CLARO]),
    ]
    if encabezado:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), VERDE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                   ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    for col in alinear_derecha:
        estilo.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    t.setStyle(TableStyle(estilo))
    return t


def generar_pdf(plan) -> bytes:
    """Genera el reporte del plan (objeto PlanRuta) y devuelve los bytes del PDF."""
    res = plan.resultado
    r, c = res["resumen"], res["comparacion_secuencial"]
    ciclo, carbono = calcular_ciclo_vida(res), calcular_carbono(res)

    est = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=est["Title"], textColor=VERDE, fontSize=18)
    h2 = ParagraphStyle("h2", parent=est["Heading2"], textColor=VERDE, fontSize=12, spaceBefore=10)
    cuerpo = ParagraphStyle("cuerpo", parent=est["BodyText"], fontSize=9.5, leading=13)
    nota = ParagraphStyle("nota", parent=cuerpo, fontSize=8, textColor=colors.HexColor("#424242"))

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title=f"Reporte de sostenibilidad - Plan {plan.id}",
                            author="EcoLogística Lima")
    historia = [
        Paragraph("Reporte de sostenibilidad", h1),
        Paragraph(f"<b>DistriRápido S.A.C.</b> · Plan N° {plan.id} · Fecha de reparto: {res['fecha']} · "
                  f"Generado: {plan.creado_en:%d/%m/%Y %H:%M}", cuerpo),
        Spacer(1, 6),
    ]

    # 1) Resumen
    historia += [Paragraph("1. Resumen del día", h2), _tabla([
        ["Indicador", "Valor"],
        ["Rutas / vehículos usados", str(r["vehiculos_usados"])],
        ["Entregas planificadas", str(r["entregas"])],
        ["Distancia total", f"{_num(r['distancia_total_km'])} km (ahorro {_num(c['ahorro_km_pct'])} % vs. ruta secuencial)"],
        ["Combustible", f"{_num(r['combustible_l'])} L (ahorro {_num(max(0, c['ahorro_combustible_l']))} L)"],
        ["Emisiones de CO2", f"{_num(r['co2_kg'])} kg (ahorro {_num(c['ahorro_co2_kg'])} kg, {_num(c['ahorro_co2_pct'])} %)"],
        ["Entregas a tiempo", f"{_num(r['cumplimiento_ventanas_pct'])} % (sin optimizar: {_num(c['cumplimiento_base_pct'])} %)"],
    ], [5.5 * cm, 11.9 * cm])]

    # 2) Emisiones por ruta
    filas = [["Ruta", "Placa", "Tipo", "Km", "Litros", "CO2 (kg)", "Paradas"]]
    for ruta in res["rutas"]:
        v = ruta["vehiculo"]
        filas.append([str(ruta["ruta"]), escape(v["placa"]), v["tipo"], _num(ruta["distancia_km"]),
                      _num(ruta["combustible_l"]), _num(ruta["co2_kg"]), str(ruta["num_paradas"])])
    filas.append(["", "", "Total", _num(r["distancia_total_km"]), _num(r["combustible_l"]),
                  _num(r["co2_kg"]), str(r["entregas"])])
    t = _tabla(filas, [1.5 * cm, 3 * cm, 3 * cm, 2.4 * cm, 2.4 * cm, 2.6 * cm, 2.5 * cm],
               alinear_derecha=(3, 4, 5, 6))
    t.setStyle(TableStyle([("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]))
    historia += [Paragraph("2. Emisiones de CO2 por ruta", h2), t, Paragraph(
        f"CO2 = km recorridos × factor de emisión del vehículo. Referencia: {cfg.FACTOR_EMISION_DIESEL_KG_L} kg "
        "CO2 por litro de diésel (IPCC / GHG Protocol), metodología coherente con la ISO 14083.", nota)]

    # 3) Ciclo de vida
    total = ciclo["total_dia"]
    filas = [["Componente", "Costo del día", "%"]]
    for nombre, clave in [("Combustible (diésel S/ 17.50 por galón)", "combustible"),
                          ("Mantenimiento (S/ 1.20 por km)", "mantenimiento"),
                          ("Conductores (S/ 1,500 al mes)", "conductores"),
                          ("Depreciación (20 % anual)", "depreciacion"),
                          ("Seguros (SOAT + vehicular)", "seguros")]:
        filas.append([nombre, _soles(ciclo[clave]), f"{100 * ciclo[clave] / total:.1f} %" if total else "-"])
    filas.append(["Total costo de ciclo de vida", _soles(total), "100 %"])
    t = _tabla(filas, [9 * cm, 4.2 * cm, 4.2 * cm], alinear_derecha=(1, 2))
    t.setStyle(TableStyle([("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]))
    historia += [Paragraph("3. Costo del ciclo de vida de la flota (por día de reparto)", h2), t, Paragraph(
        f"Además, la optimización evita {_soles(c['penalidad_evitada_soles'])} en penalidades por entregas "
        f"tardías y ahorra {_soles(c['ahorro_variable_soles'])} en combustible y mantenimiento. "
        f"Depreciación y seguros se prorratean entre {cfg.DIAS_LABORABLES_ANIO} días laborables al año.", nota)]

    # 4) Créditos de carbono y cero neto
    historia += [Paragraph("4. Créditos de carbono y meta de cero carbono neto", h2), _tabla([
        ["Indicador", "Valor"],
        ["Precio de referencia del crédito de carbono", f"{_soles(cfg.PRECIO_CREDITO_CARBONO_TON)} por tonelada de CO2"],
        ["CO2 evitado hoy frente a ruta secuencial", f"{carbono['ahorro_ton_dia']:.3f} t"],
        ["Ahorro equivalente en créditos de carbono", _soles(carbono["ahorro_creditos_soles"])],
        ["Costo de compensar las emisiones de hoy", _soles(carbono["costo_compensar_dia"])],
        ["Proyección mensual (a ritmo de hoy)", f"{carbono['co2_mes_ton']:.2f} t de CO2 "
                                                f"({carbono['pct_vs_base']:.0f} % de la línea base de {cfg.LINEA_BASE_CO2_TON_MES} t/mes)"],
        ["Árboles para compensar un año", f"{_num(carbono['arboles_anio'], 0)} árboles "
                                          f"({cfg.KG_CO2_POR_ARBOL_ANIO:.0f} kg CO2 por árbol al año)"],
    ], [7 * cm, 10.4 * cm])]
    paso = 100 / cfg.META_CERO_NETO_ANIOS
    filas = [["Año", "Reducción acumulada de emisiones", "Cómo se logra"],
             ["1", f"{paso:.0f} %", "Optimización de rutas y renovación de los vehículos de más de 15 años"],
             ["2", f"{2 * paso:.0f} %", "Conversión a GNV y primeras unidades eléctricas"],
             ["3", "100 % neto", "Flota de bajas emisiones + compensación con reforestación (Lomas de Lima, Parque Zonal Huáscar)"]]
    historia += [Spacer(1, 6), _tabla(filas, [1.3 * cm, 5.1 * cm, 11 * cm]), Paragraph(
        "Los valores de la hoja de ruta son metas del proyecto (RES-02), no resultados medidos. "
        "Los supuestos de costos y precios están en la documentación del proyecto.", nota)]

    doc.build(historia)
    return buffer.getvalue()