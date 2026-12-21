# -*- coding: utf-8 -*-
"""Générateur des deux rapports Pentaho Report Designer (.prpt) de CampusPulse.

Les rapports sont des bundles natifs Pentaho Reporting Classic 9.4 (ZIP de fichiers XML).
Ils se connectent DIRECTEMENT au Data Warehouse SQL Server CampusPulse_DW via JDBC
(driver com.microsoft.sqlserver.jdbc.SQLServerDriver) : aucune saisie manuelle de données.
Les paramètres (listes déroulantes) sont liés à la requête SQL par ${param} et alimentés
par des requêtes SQL exécutées sur le DW.

Usage :
    python generer_prpt.py [dossier_de_sortie]
"""
from __future__ import annotations

import os
import sys
import zipfile
from xml.sax.saxutils import escape

MIMETYPE = "application/vnd.pentaho.reporting.classic"
JDBC_DRIVER = "com.microsoft.sqlserver.jdbc.SQLServerDriver"
JDBC_URL = ("jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;"
            "encrypt=true;trustServerCertificate=true;integratedSecurity=true")

NS_LAYOUT = "http://reporting.pentaho.org/namespaces/engine/classic/bundle/layout/1.0"
NS_STYLE = "http://reporting.pentaho.org/namespaces/engine/classic/bundle/style/1.0"
NS_CORE = "http://reporting.pentaho.org/namespaces/engine/attributes/core"
NS_HTML = "http://reporting.pentaho.org/namespaces/engine/attributes/html"
NS_SWING = "http://reporting.pentaho.org/namespaces/engine/attributes/swing"
NS_PDF = "http://reporting.pentaho.org/namespaces/engine/attributes/pdf"
NS_WIZARD = "http://reporting.pentaho.org/namespaces/engine/attributes/wizard"
NS_RD = "http://reporting.pentaho.org/namespaces/report-designer/2.0"
NS_SQL = "http://jfreereport.sourceforge.net/namespaces/datasources/sql"

NAVY = "#12324f"
STEEL = "#2c5f8a"
LIGHT = "#dce8f2"
TEAL = "#2c7a7b"
GRID = "#e2e8f0"

# --------------------------------------------------------------------------- #
#  Requêtes SQL exécutées par le moteur Pentaho Reporting (via JDBC)           #
# --------------------------------------------------------------------------- #
SQL_R1 = """SELECT p.AnneeUniversitaire, p.CodeSemestre, f.CodeFiliere, f.NomFiliere,
       COUNT(DISTINCT fr.IDInscriptionSource) AS NbInscriptions,
       CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS MoyenneGraph,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyFinaleTxt,
       CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS TauxAbsencePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS VARCHAR(12)), '.', ',') + ' %', 'n.d.') AS VARCHAR(16)) AS TauxAbsencePctTxt,
       SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) AS NbModulesAdmis,
       SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END) AS NbModulesEvalues,
       CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS TauxReussitePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ',') + ' %', 'n.d.') AS VARCHAR(14)) AS TauxReussiteTxt
FROM dbo.vw_FactResultatModule fr
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey
JOIN dbo.DimFiliere f ON f.FiliereKey = fr.FiliereKey
JOIN dbo.FactInscription fi ON fi.IDInscriptionSource = fr.IDInscriptionSource
WHERE (${p_annee} = 'TOUTES' OR p.AnneeUniversitaire = ${p_annee})
  AND (${p_semestre} = 'TOUS' OR p.CodeSemestre = ${p_semestre})
GROUP BY p.AnneeUniversitaire, p.CodeSemestre, f.CodeFiliere, f.NomFiliere
ORDER BY p.AnneeUniversitaire, p.CodeSemestre, f.NomFiliere"""

SQL_R2 = """SELECT f.NomFiliere, f.CodeFiliere, p.AnneeUniversitaire, p.CodeSemestre,
       m.CodeModule, m.LibelleModule, REPLACE(CAST(CAST(m.Coefficient AS DECIMAL(4,2)) AS VARCHAR(8)), '.', ',') AS Coefficient,
       COUNT(*) AS NbEtudiantsEvalues,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteCC) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyCC_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteTP) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyTP_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteExamen) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyExamen_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyFinale_Txt,
       SUM(fr.NbAbsences) AS TotalAbsences, SUM(fr.NbSeances) AS TotalSeances,
       CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS TauxAbsencePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS VARCHAR(12)), '.', ',') + ' %', 'n.d.') AS VARCHAR(16)) AS TauxAbsencePctTxt,
       SUM(CASE WHEN fr.StatutExamen = 'ABS' THEN 1 ELSE 0 END) AS NbAbsentsExamen,
       CASE WHEN COUNT(fr.NoteExamen) = 0 THEN 'n.d.'
            ELSE CAST(SUM(CASE WHEN fr.StatutExamen = 'ABS' THEN 1 ELSE 0 END) AS VARCHAR(6)) END AS NbAbsentsExamenTxt,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ',') + ' %', 'n.d.') AS VARCHAR(14)) AS TauxReussite_Txt,
       CAST('Taux d''absence' AS VARCHAR(30)) AS SerieUnique,
       RIGHT(m.CodeModule, 5) AS ModuleCourt
FROM dbo.vw_FactResultatModule fr
JOIN dbo.DimModule m ON m.ModuleKey = fr.ModuleKey
JOIN dbo.DimFiliere f ON f.FiliereKey = fr.FiliereKey
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey
WHERE (${p_filiere} = 'TOUTES' OR f.CodeFiliere = ${p_filiere})
  AND (${p_semestre} = 'TOUS' OR p.CodeSemestre = ${p_semestre})
GROUP BY f.NomFiliere, f.CodeFiliere, p.AnneeUniversitaire, p.CodeSemestre, m.CodeModule, m.LibelleModule, m.Coefficient
ORDER BY f.NomFiliere, p.AnneeUniversitaire, p.CodeSemestre, m.CodeModule"""

Q_LISTE_ANNEES = ("SELECT 'TOUTES' AS Annee, 0 AS Ordre UNION ALL "
                  "SELECT DISTINCT AnneeUniversitaire, 1 AS Ordre FROM dbo.DimPeriode "
                  "ORDER BY Ordre, Annee")
Q_LISTE_SEMESTRES = ("SELECT 'TOUS' AS Semestre, 0 AS Ordre UNION ALL "
                     "SELECT DISTINCT CodeSemestre, 1 AS Ordre FROM dbo.DimPeriode "
                     "ORDER BY Ordre, Semestre")
Q_LISTE_FILIERES = ("SELECT 'TOUTES' AS CodeFiliere, 0 AS Ordre UNION ALL "
                    "SELECT CodeFiliere, 1 AS Ordre FROM dbo.DimFiliere "
                    "ORDER BY Ordre, CodeFiliere")


# --------------------------------------------------------------------------- #
#  Helpers XML                                                                #
# --------------------------------------------------------------------------- #
def attr(value: str) -> str:
    return escape(str(value), {'"': "&quot;"})


def _spatial(x, y, w, h) -> str:
    return f'<style:spatial-styles x="{x}" y="{y}" min-width="{w}" min-height="{h}"/>'


def _border(color=GRID, width=0.4, padding="2") -> str:
    return (f'<style:border-styles border-width="{width}" border-break-width="0" border-color="{color}" '
            'border-break-color="black" border-style="solid" border-break-style="none" '
            f'border-radius-width="0" border-radius-height="0" padding="{padding}"/>')


def _el_style(align, color, bold, size, x, y, w, h, bg=None, border=None, va="middle", wrap=False) -> str:
    return (f'<style:common-styles alignment="{align}" vertical-alignment="{va}"/>'
            f'<style:content-styles color="{color}"/>'
            f'<style:text-styles font-face="Arial" bold="{str(bold).lower()}" italic="false" embedded="false" '
            f'underline="false" excel-text-wrapping="{str(wrap).lower()}" font-size="{int(size)}"/>'
            + _spatial(x, y, w, h)
            + (border if border else _border(bg, 0.0, "0") if bg else '<style:border-styles padding="0"/>'))


def label(text, x, y, w, h, size=8, bold=False, color=NAVY, align="left", bg=None, va="middle", border=None) -> str:
    styles = _el_style(align, color, bold, size, x, y, w, h, bg=bg, border=border, va=va)
    return (f'<label core:element-type="label"><style:element-style>{styles}</style:element-style>'
            f'<core:value>{escape(text)}</core:value></label>')


def text_field(field, x, y, w, h, size=7, bold=False, color="#1a202c", align="left", bg=None, border=None) -> str:
    styles = _el_style(align, color, bold, size, x, y, w, h, bg=bg, border=border)
    return (f'<text-field core:element-type="text-field" core:field="{attr(field)}">'
            f'<style:element-style>{styles}</style:element-style></text-field>')


def message(field, x, y, w, h, size=7, bold=False, color=NAVY, align="right") -> str:
    """Champ « message » Pentaho (ex. $(PageofPages)) pour les bandes de page (namespace layout)."""
    return (f'<layout:message core:null-value="" core:element-type="message" core:name="">'
            '<element-style>'
            f'<common-styles alignment="{align}" vertical-alignment="middle"/>'
            f'<content-styles color="{color}"/>'
            f'<text-styles font-face="Arial" bold="{str(bold).lower()}" italic="false" embedded="false" '
            f'underline="false" excel-text-wrapping="false" font-size="{int(size)}"/>'
            f'<spatial-styles x="{x}" y="{y}" min-width="{w}" min-height="{h}" max-width="32767" max-height="32767"/>'
            '<border-styles padding="0"/>'
            f'</element-style><core:value>{escape(field)}</core:value></layout:message>')


def rectangle(x, y, w, h, fill=NAVY, draw=False) -> str:
    return (f'<rectangle core:element-type="rectangle" core:arc-width="0.0" core:arc-height="0.0">'
            '<style:element-style>'
            f'<style:content-styles draw-shape="{str(draw).lower()}" fill-shape="true" scale="true" '
            f'color="{fill}" fill-color="{fill}" stroke-weight="0.5" stroke-style="solid"/>'
            f'<style:spatial-styles x="{x}" y="{y}" min-width="{w}" min-height="{h}"/>'
            '<style:border-styles padding="0"/></style:element-style></rectangle>')


def band(name: str, height: float, content: str, pagebreak_before: bool = False) -> str:
    """Bande de niveau rapport / groupe (layout canvas)."""
    bs = ' layout="canvas"' + (' pagebreak-before="true"' if pagebreak_before else "")
    return (f'<root-level-content core:element-type="{name}" core:name="{name}" report-designer:visual-height="{height}">'
            f'<style:element-style><style:band-styles{bs}/><style:common-styles avoid-page-break="true"/>'
            f'<style:spatial-styles min-height="{height}"/></style:element-style>{content}</root-level-content>')


def empty_group_footer() -> str:
    return ('<group-footer><root-level-content report-designer:hideInLayoutGUI="true" core:element-type="group-footer">'
            '<style:element-style><style:common-styles avoid-page-break="true"/></style:element-style>'
            '</root-level-content></group-footer>')


def _layout_children(xml: str) -> str:
    """Dans styles.xml, les enfants des bandes page-header/page-footer sont dans le namespace layout."""
    return (xml.replace("<label ", "<layout:label ").replace("</label>", "</layout:label>")
               .replace("<rectangle ", "<layout:rectangle ").replace("</rectangle>", "</layout:rectangle>"))


# --------------------------------------------------------------------------- #
#  Graphique à barres (legacy-charts)                                          #
# --------------------------------------------------------------------------- #
BOOL_PROPS = {"rangeStickyZero", "showLegend", "showBorder", "rangeIncludesZero", "returnFileNameOnly",
              "chartSectionOutline", "antiAlias", "drawLegendBorder", "logarithmicAxis", "itemsLabelVisible",
              "returnImageReference", "stackedBarRenderPercentages", "humanReadableLogarithmicFormat",
              "drawBarOutline", "stacked", "useDrawable", "showGridlines", "threeD"}


def bar_chart(x, y, w, h, *, category_col, series_col, value_col, title="", value_axis_label="",
              series_colors=NAVY + ",#2f855a,#d69e2e,#c53030", range_max=None, tick_format="0.0",
              title_font="Arial-BOLD-11", label_font="Arial-PLAIN-7", legend_font="Arial-PLAIN-7",
              range_title_font="Arial-PLAIN-7", show_legend=True, items_label_visible=True,
              max_bar_width=28.0, label_rotation=0.0, data_source="Data Collector 0", reset_group="") -> str:
    props = {
        "rangeTickFormatString": tick_format,
        "rangeStickyZero": "false",
        "backgroundColor": "#ffffff",
        "showLegend": "true" if show_legend else "false",
        "chartHeight": "0",
        "showBorder": "false",
        "titleText": title,
        "plotBackgroundAlpha": "1.0",
        "chartSectionOutline": "false",
        "titleField": "",
        "valueAxisLabel": value_axis_label,
        "rangeIncludesZero": "true",
        "returnFileNameOnly": "false",
        "seriesColor": series_colors,
        "rangePeriodCount": "0.0",
        "legendBackgroundColor": "#ffffff",
        "titleFont": title_font,
        "categoricalLabelDecimalFormat": "0.0",
        "categoryMargin": "0.12",
        "antiAlias": "true",
        "drawLegendBorder": "false",
        "maxCategoryLabelWidthRatio": "20.0",
        "horizontal": "false",
        "labelFont": label_font,
        "legendTextColor": "#1a202c",
        "plotForegroundAlpha": "0.85",
        "dataSource": data_source,
        "categoryAxisLabel": "",
        "logarithmicAxis": "false",
        "noDataMessage": "CHART.USER_NO_DATA_AVAILABLE",
        "itemsLabelVisible": "true" if items_label_visible else "false",
        "returnImageReference": "false",
        "legendFont": legend_font,
        "title": title,
        "stackedBarRenderPercentages": "false",
        "categoricalItemLabelRotation": "0.0",
        "humanReadableLogarithmicFormat": "false",
        "drawBarOutline": "false",
        "legendLocation": "bottom",
        "stacked": "false",
        "useDrawable": "true",
        "chartWidth": "0",
        "itemMargin": "0.0",
        "rangeTitleFont": range_title_font,
        "maxBarWidth": str(max_bar_width),
        "categoricalLabelFormat": "{2}",
        "plotBackgroundColor": "#f7fafc",
        "rangeMinimum": "0.0",
        "showGridlines": "true",
        "threeD": "false",
        "labelRotation": str(label_rotation),
    }
    if range_max is not None:
        props["rangeMaximum"] = str(range_max)
    bits = []
    for k, v in props.items():
        if k in BOOL_PROPS:
            bits.append(f'<property name="{k}" class="java.lang.Boolean">{escape(v)}</property>')
        else:
            bits.append(f'<property name="{k}">{escape(v)}</property>')
    props_xml = "".join(bits)
    collector = (
        '<expression attribute-namespace="http://reporting.pentaho.org/namespaces/engine/classic/legacy/charting/1.0" '
        'attribute-name="primary-dataset-expression" '
        'class="org.pentaho.plugin.jfreereport.reportcharts.collectors.CategorySetDataCollector">'
        '<properties>'
        f'<property name="seriesColumn">{escape(series_col)}</property>'
        f'<property name="categoryColumn">{escape(category_col)}</property>'
        '<property name="seriesName"></property>'
        f'<property name="valueColumn">{escape(value_col)}</property>'
        + (f'<property name="resetGroup">{escape(reset_group)}</property>' if reset_group else '')
        + '</properties></expression>'
    )
    expr = (
        '<attribute-expression namespace="http://reporting.pentaho.org/namespaces/engine/attributes/core" '
        'name="value" class="org.pentaho.plugin.jfreereport.reportcharts.BarChartExpression">'
        f'<properties>{props_xml}</properties></attribute-expression>'
    )
    return (
        '<legacy-charts:legacy-chart core:element-type="legacy-chart" '
        'xmlns:legacy-charts="http://reporting.pentaho.org/namespaces/engine/classic/legacy/charting/1.0">'
        f'<style:element-style><style:spatial-styles x="{x}" y="{y}" min-width="{w}" min-height="{h}"/></style:element-style>'
        + collector + expr + '</legacy-charts:legacy-chart>'
    )


# --------------------------------------------------------------------------- #
#  Bundle .prpt                                                                #
# --------------------------------------------------------------------------- #
def manifest_xml(files) -> str:
    entries = "".join(f'  <manifest:file-entry manifest:full-path="{f}" manifest:media-type="text/xml"/>\n'
                      for f in files if f != "mimetype")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">\n'
            f'  <manifest:file-entry manifest:full-path="/" manifest:media-type="{MIMETYPE}"/>\n'
            + entries + '</manifest:manifest>\n')


def meta_xml(title: str, description: str, subject: str = "Projet BI & Data Mining CAMPUSPULSE") -> str:
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <office:meta>
    <meta:creation-date>2026-12-21T15:00:00 CET</meta:creation-date>
    <meta:keywords>CAMPUSPULSE, Pentaho Report Designer, SQL Server, JDBC, BI, donnees fictives</meta:keywords>
    <meta:generator>Pentaho Report Designer 9.4.0.0-343 (bundle XML)</meta:generator>
    <dc:creator>CampusPulse - Projet BI &amp; Data Mining (ENSA Fes)</dc:creator>
    <dc:title>{escape(title)}</dc:title>
    <dc:description>{escape(description)}</dc:description>
    <dc:subject>{escape(subject)}</dc:subject>
    <dc:date>2026-12-21T15:00:00 CET</dc:date>
  </office:meta>
</office:document-meta>
'''


def page_bands_xml(footer_left: str, footer_center: str, header_content: str = None, header_height: float = 14) -> str:
    if header_content is None:
        hdr = _layout_children(
            label("CAMPUSPULSE — Pilotage académique", 0, 0, 300, 10, size=7, bold=True, color=NAVY, align="left")
            + label("Pentaho Report Designer 9.4 · source JDBC : CampusPulse_DW (SQL Server)", 255, 0, 300, 10, size=6,
                    color="#718096", align="right")
            + rectangle(0, 11, 555, 0.6, fill=NAVY)
        )
    else:
        hdr = _layout_children(header_content)
    ftr = _layout_children(
        rectangle(0, 0, 555, 0.6, fill="#cbd5e0")
        + label(footer_left, 0, 3, 250, 10, size=6, color="#4a5568", align="left")
        + label(footer_center, 150, 3, 270, 10, size=6, color="#4a5568", align="center")
    ) + message("Page $(PageofPages)", 455, 3, 100, 10, size=7, bold=True, color=NAVY, align="right")
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<style xmlns="{NS_STYLE}" xmlns:style="{NS_STYLE}" xmlns:layout="{NS_LAYOUT}" xmlns:core="{NS_CORE}" xmlns:html="{NS_HTML}" xmlns:swing="{NS_SWING}" xmlns:pdf="{NS_PDF}">
  <page-definition horizontal-span="1" vertical-span="1" pageformat="A4" orientation="portrait" margin-top="20" margin-left="20" margin-bottom="34" margin-right="20"/>
  <layout:watermark core:element-type="watermark" core:name="Watermark" xmlns:report-designer="{NS_RD}" report-designer:hideInLayoutGUI="true">
    <element-style><common-styles avoid-page-break="true"/></element-style>
  </layout:watermark>
  <layout:page-header core:element-type="page-header" core:name="PageHeader" xmlns:report-designer="{NS_RD}" report-designer:visual-height="{header_height}">
    <element-style><band-styles layout="canvas"/><common-styles avoid-page-break="true"/><page-band-styles display-on-first-page="true" display-on-last-page="true" sticky="false"/><spatial-styles min-height="{header_height}"/></element-style>
    {hdr}
  </layout:page-header>
  <layout:page-footer core:element-type="page-footer" core:name="PageFooter" xmlns:report-designer="{NS_RD}" report-designer:visual-height="16.0">
    <element-style><band-styles layout="canvas"/><common-styles avoid-page-break="true"/><page-band-styles display-on-first-page="true" display-on-last-page="true" sticky="false"/><spatial-styles min-height="16"/></element-style>
    {ftr}
  </layout:page-footer>
</style>
'''


def datadefinition_xml(params: list[dict], query_name: str) -> str:
    pxml = []
    for p in params:
        pxml.append(
            f'    <list-parameter name="{p["name"]}" allow-multi-selection="false" strict-values="true" mandatory="false" '
            f'type="java.lang.String" query="{p["query"]}" key-column="{p["key"]}" value-column="{p["value"]}" '
            f'default-value="{escape(p["default"])}">\n'
            '      <attribute namespace="http://reporting.pentaho.org/namespaces/engine/parameter-attributes/core" name="parameter-render-type">dropdown</attribute>\n'
            f'      <attribute namespace="http://reporting.pentaho.org/namespaces/engine/parameter-attributes/core" name="label">{escape(p["label"])}</attribute>\n'
            '      <attribute namespace="http://reporting.pentaho.org/namespaces/engine/parameter-attributes/core" name="mandatory">false</attribute>\n'
            '    </list-parameter>'
        )
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<data-definition xmlns="http://reporting.pentaho.org/namespaces/engine/classic/bundle/data/1.0">
  <parameter-definition>
{chr(10).join(pxml)}
  </parameter-definition>
  <data-source report-query="{query_name}" limit="-1" timeout="0" ref="datasources/compound-ds.xml"/>
  <expression name="PageofPages" class="org.pentaho.reporting.engine.classic.core.function.PageOfPagesFunction">
    <properties>
      <property name="format">{{0}} / {{1}}</property>
      <property name="pageIncrement">1</property>
      <property name="startPage">1</property>
    </properties>
  </expression>
</data-definition>
'''


def sql_ds_xml(query_name: str, query: str, list_queries: dict) -> str:
    qs = [f'    <data:query name="{query_name}"><data:static-query><![CDATA[{query}]]></data:static-query></data:query>']
    for name, sql in list_queries.items():
        qs.append(f'    <data:query name="{name}"><data:static-query><![CDATA[{sql}]]></data:static-query></data:query>')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<data:sql-datasource xmlns:data="{NS_SQL}">
  <data:config label-mapping="true"/>
  <data:connection>
    <data:driver>{JDBC_DRIVER}</data:driver>
    <data:url>{escape(JDBC_URL)}</data:url>
  </data:connection>
  <data:query-definitions>
{chr(10).join(qs)}
  </data:query-definitions>
</data:sql-datasource>
'''


def write_prpt(path: str, *, title: str, description: str, footer_left: str, footer_center: str, params: list,
               query_name: str, query: str, list_queries: dict, layout: str,
               header_content: str = None, header_height: float = 14) -> None:
    files = {
        "META-INF/manifest.xml": manifest_xml(["mimetype", "META-INF/manifest.xml", "meta.xml", "content.xml",
                                                "datadefinition.xml", "dataschema.xml", "datasources/compound-ds.xml",
                                                "datasources/sql-ds.xml", "layout.xml", "settings.xml", "styles.xml"]),
        "meta.xml": meta_xml(title, description),
        "content.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<content xmlns="http://reporting.pentaho.org/namespaces/engine/classic/bundle/content/1.0"/>\n',
        "datadefinition.xml": datadefinition_xml(params, query_name),
        "dataschema.xml": ('<?xml version="1.0" encoding="UTF-8"?>\n<data-schema xmlns="http://reporting.pentaho.org/namespaces/engine/classic/dataschema/1.0" '
                           'xmlns:core="http://reporting.pentaho.org/namespaces/engine/meta-attributes/core" '
                           'xmlns:database="http://reporting.pentaho.org/namespaces/engine/meta-attributes/database" '
                           'xmlns:expressions="http://reporting.pentaho.org/namespaces/engine/meta-attributes/expressions" '
                           'xmlns:formatting="http://reporting.pentaho.org/namespaces/engine/meta-attributes/formatting" '
                           'xmlns:numeric="http://reporting.pentaho.org/namespaces/engine/meta-attributes/numeric" '
                           'xmlns:style="http://reporting.pentaho.org/namespaces/engine/meta-attributes/style"></data-schema>\n'),
        "datasources/compound-ds.xml": '<data:compound-datasource xmlns:data="http://reporting.pentaho.org/namespaces/datasources/compound/1.0"><data:data-factory href="sql-ds.xml"/></data:compound-datasource>\n',
        "datasources/sql-ds.xml": sql_ds_xml(query_name, query, list_queries),
        "layout.xml": layout,
        "settings.xml": ('<?xml version="1.0" encoding="UTF-8"?>\n<settings xmlns="http://reporting.pentaho.org/namespaces/engine/classic/bundle/settings/1.0">'
                         '<configuration><property name="org.pentaho.reporting.engine.core.layout.fontrenderer.UseMaxCharBounds">true</property></configuration>'
                         '<runtime></runtime></settings>\n'),
        "styles.xml": page_bands_xml(footer_left, footer_center, header_content, header_height),
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", MIMETYPE, compress_type=zipfile.ZIP_STORED)
        for name, content in files.items():
            z.writestr(name, content.encode("utf-8"))


def master_layout(name: str, header_xml: str, body_xml: str, footer_xml: str = "") -> str:
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<layout xmlns="{NS_LAYOUT}" xmlns:style="{NS_STYLE}" xmlns:core="{NS_CORE}" xmlns:html="{NS_HTML}" xmlns:swing="{NS_SWING}" xmlns:pdf="{NS_PDF}" xmlns:wizard="{NS_WIZARD}" xmlns:report-designer="{NS_RD}" core:element-type="master-report" core:name="{attr(name)}">
  <style:element-style><style:text-styles font-face="Arial"/></style:element-style>
  {header_xml}
  {body_xml}
  {footer_xml}
</layout>
'''


def column_header_band(cols, y, height, header_align="center") -> str:
    parts = [rectangle(0, y, 555, height, fill=STEEL)]
    x = 0.0
    for col in cols:
        parts.append(label(col["label"], x + 2, y, col["w"] - 4, height, size=6, bold=True, color="#ffffff", align=col.get("halign", header_align)))
        x += col["w"]
    return "".join(parts)


def detail_band_r1(cols, row_h) -> str:
    x = 0.0
    parts = []
    for col in cols:
        parts.append(text_field(col["field"], x + 3, 0.0, col["w"] - 6, row_h - 1.0, size=7,
                                bold=col.get("bold", False), color=col.get("color", "#1a202c"), align=col["align"]))
        x += col["w"]
    parts.append(rectangle(0, row_h - 0.5, 555, 0.35, fill=GRID))
    return ('<details><root-level-content core:element-type="itemband" core:name="Detail" '
            f'report-designer:visual-height="{row_h}">'
            '<style:element-style><style:band-styles layout="canvas"/><style:common-styles avoid-page-break="true"/>'
            f'<style:spatial-styles min-height="{row_h - 0.5}"/></style:element-style>'
            + "".join(parts) + '</root-level-content></details>')


def no_data_band(text) -> str:
    return ('<no-data><root-level-content report-designer:hideInLayoutGUI="true" core:element-type="no-data-band">'
            '<style:element-style><style:common-styles avoid-page-break="true"/></style:element-style>'
            '<label core:element-type="label"><style:element-style><style:text-styles font-size="9"/>'
            '<style:spatial-styles x="0" y="4" min-width="555" min-height="16"/><style:border-styles padding="0"/>'
            f'</style:element-style><core:value>{escape(text)}</core:value></label></root-level-content></no-data>')


def details_footer_empty() -> str:
    return ('<details-footer report-designer:hideInLayoutGUI="true" core:element-type="details-footer">'
            '<style:element-style><style:common-styles avoid-page-break="true"/></style:element-style></details-footer>')


# --------------------------------------------------------------------------- #
#  RAPPORT 1 — Performance académique (par année, semestre et filière)        #
# --------------------------------------------------------------------------- #
COLS_R1 = [
    {"field": "CodeFiliere", "label": "Code", "w": 44, "align": "center", "bold": True, "color": NAVY},
    {"field": "NomFiliere", "label": "Filière", "w": 150, "align": "left"},
    {"field": "NbInscriptions", "label": "Inscrits", "w": 52, "align": "center"},
    {"field": "MoyFinaleTxt", "label": "Moyenne finale", "w": 67, "align": "center", "bold": True, "color": NAVY},
    {"field": "TauxAbsencePctTxt", "label": "Taux d'absence", "w": 62, "align": "center"},
    {"field": "NbModulesAdmis", "label": "Modules admis", "w": 55, "align": "center"},
    {"field": "NbModulesEvalues", "label": "Modules évalués", "w": 55, "align": "center"},
    {"field": "TauxReussiteTxt", "label": "Taux de réussite", "w": 70, "align": "center"},
]
assert sum(c["w"] for c in COLS_R1) == 555


def build_r1(path: str) -> None:
    # --- en-tête de rapport
    header_content = (
        label("RAPPORT 1  ·  PERFORMANCE ACADÉMIQUE", 0, 0, 360, 10, size=7, bold=True, color=TEAL)
        + label("Performance académique par année, semestre et filière", 0, 10, 555, 22, size=16, bold=True, color=NAVY)
        + label("CampusPulse — Data Warehouse SQL Server (CampusPulse_DW) · Données fictives, usage pédagogique uniquement",
                0, 32, 555, 10, size=7, color="#4a5568")
        + rectangle(0, 45, 555, 20, fill="#edf2f7")
        + label("Année universitaire :", 8, 45, 84, 20, size=7, bold=True, color="#2d3748")
        + text_field("p_annee", 94, 45, 92, 20, size=8, bold=True, color=NAVY)
        + label("Semestre :", 200, 45, 46, 20, size=7, bold=True, color="#2d3748")
        + text_field("p_semestre", 248, 45, 60, 20, size=8, bold=True, color=NAVY)
        + label("Filtres appliqués à la requête JDBC — valeurs par défaut : TOUTES / TOUS", 316, 45, 231, 20, size=6,
                color="#718096", align="right")
    )
    header_xml = f'<report-header>{band("report-header", 67, header_content)}</report-header>'

    # --- groupe Année universitaire
    annee_header = band("group-header", 22,
        rectangle(0, 1, 555, 20, fill=NAVY)
        + label("ANNÉE UNIVERSITAIRE", 8, 1, 100, 20, size=6, bold=True, color="#cfe0ee")
        + text_field("AnneeUniversitaire", 112, 1, 130, 20, size=10, bold=True, color="#ffffff")
        + label("Regroupement par année puis par semestre", 300, 1, 247, 20, size=6, color="#cfe0ee", align="right"))

    # --- groupe Semestre (en-tête : libellé du semestre + ligne d'en-tête des colonnes)
    sem_header = band("group-header", 27,
        label("Semestre", 8, 0, 46, 13, size=7, bold=True, color=STEEL)
        + text_field("CodeSemestre", 56, 0, 40, 13, size=9, bold=True, color=NAVY)
        + label("Résultats agrégés par filière — moyenne des notes finales de module (sur 20)", 110, 0, 437, 13, size=6,
                color="#718096")
        + column_header_band(COLS_R1, 13.5, 13.5))

    detail = detail_band_r1(COLS_R1, 13.0)
    inner = (
        '<group core:element-type="relational-group" core:name="Groupe_Semestre" core:group-fields="CodeSemestre">'
        '<style:element-style/><fields><field>CodeSemestre</field></fields>'
        f'<group-header>{sem_header}</group-header>'
        f'<data-body core:element-type="group-data-body">{detail}{no_data_band("Aucune donnée pour ces critères.")}{details_footer_empty()}</data-body>'
        + empty_group_footer() + '</group>'
    )
    outer = (
        '<group core:element-type="relational-group" core:name="Groupe_Annee" core:group-fields="AnneeUniversitaire">'
        '<style:element-style/><fields><field>AnneeUniversitaire</field></fields>'
        f'<group-header>{annee_header}</group-header>'
        f'<group-body><style:element-style/>{inner}</group-body>'
        + empty_group_footer() + '</group>'
    )

    # --- pied de rapport : synthèse graphique
    chart1 = bar_chart(0, 31, 555, 176,
        category_col="CodeSemestre", series_col="NomFiliere", value_col="MoyenneGraph",
        value_axis_label="Moyenne / 20", series_colors=NAVY + ",#2f855a,#d69e2e,#c53030",
        range_max=16.0, show_legend=True, items_label_visible=False, max_bar_width=30.0)
    footer_content = (
        label("SYNTHÈSE GRAPHIQUE", 0, 4, 300, 9, size=7, bold=True, color=TEAL)
        + label("Moyenne finale par module (sur 20) — par semestre et par filière", 0, 15, 555, 13, size=9, bold=True, color=NAVY)
        + chart1
        + label("Lecture : S5 (2026-2027) est en cours — examen final non disponible, moyenne finale non calculée (n.d.), absente du graphique.  |  Source : CampusPulse_DW (JDBC).",
                0, 213, 555, 10, size=6, color="#718096", align="left")
    )
    footer_xml = f'<report-footer>{band("report-footer", 226, footer_content)}</report-footer>'

    layout = master_layout("CampusPulse_R1_Performance_Academique", header_xml, outer, footer_xml)
    params = [
        {"name": "p_annee", "query": "Q_liste_annees", "key": "Annee", "value": "Annee", "default": "TOUTES",
         "label": "Année universitaire"},
        {"name": "p_semestre", "query": "Q_liste_semestres", "key": "Semestre", "value": "Semestre", "default": "TOUS",
         "label": "Semestre"},
    ]
    write_prpt(path,
        title="CampusPulse — Rapport 1 — Performance académique par année, semestre et filière",
        description="Rapport global de performance académique (JDBC SQL Server CampusPulse_DW) — paramètres p_annee, p_semestre — données fictives.",
        footer_left="CampusPulse — données fictives, usage pédagogique uniquement",
        footer_center="Rapport 1 — Performance académique",
        params=params, query_name="Q_performance",
        query=SQL_R1,
        list_queries={"Q_liste_annees": Q_LISTE_ANNEES, "Q_liste_semestres": Q_LISTE_SEMESTRES},
        layout=layout)


# --------------------------------------------------------------------------- #
#  RAPPORT 2 — Résultats par module et assiduité                              #
# --------------------------------------------------------------------------- #
COLS_R2 = [
    {"field": "CodeModule", "label": "Module", "w": 62, "align": "left", "bold": True, "color": NAVY},
    {"field": "LibelleModule", "label": "Libellé du module", "w": 146, "align": "left"},
    {"field": "Coefficient", "label": "Coef.", "w": 26, "align": "center"},
    {"field": "NbEtudiantsEvalues", "label": "Eff.", "w": 30, "align": "center"},
    {"field": "MoyCC_Txt", "label": "Moy. CC", "w": 35, "align": "center"},
    {"field": "MoyTP_Txt", "label": "Moy. TP", "w": 35, "align": "center"},
    {"field": "MoyExamen_Txt", "label": "Moy. exam.", "w": 40, "align": "center"},
    {"field": "MoyFinale_Txt", "label": "Moy. finale", "w": 42, "align": "center", "bold": True, "color": NAVY},
    {"field": "TauxAbsencePctTxt", "label": "Taux abs.", "w": 43, "align": "center"},
    {"field": "NbAbsentsExamenTxt", "label": "Abs. exam.", "w": 38, "align": "center"},
    {"field": "TauxReussite_Txt", "label": "Taux réussite", "w": 58, "align": "center"},
]
assert sum(c["w"] for c in COLS_R2) == 555


def build_r2(path: str) -> None:
    # Le titre du rapport et le bandeau des paramètres sont placés dans l'en-tête de page
    # (styles.xml) afin que chaque page (une filière par page) porte le même en-tête.
    page_header_content = (
        label("CAMPUSPULSE — Pilotage académique", 0, 0, 300, 10, size=7, bold=True, color=NAVY, align="left")
        + label("Pentaho Report Designer 9.4 · source JDBC : CampusPulse_DW (SQL Server)", 255, 0, 300, 10, size=6,
                color="#718096", align="right")
        + rectangle(0, 11, 555, 0.6, fill=NAVY)
        + label("RAPPORT 2  ·  RÉSULTATS PAR MODULE ET ASSIDUITÉ", 0, 16, 360, 10, size=7, bold=True, color=TEAL)
        + label("Résultats par module et assiduité", 0, 26, 555, 20, size=15, bold=True, color=NAVY)
        + label("CampusPulse — Data Warehouse SQL Server (CampusPulse_DW) · Données fictives, usage pédagogique uniquement",
                0, 46, 555, 10, size=7, color="#4a5568")
        + rectangle(0, 58, 555, 19, fill="#edf2f7")
        + label("Filière :", 8, 58, 38, 19, size=7, bold=True, color="#2d3748")
        + message("$(p_filiere)", 46, 58, 66, 19, size=8, bold=True, color=NAVY, align="left")
        + label("Semestre :", 128, 58, 46, 19, size=7, bold=True, color="#2d3748")
        + message("$(p_semestre)", 176, 58, 62, 19, size=8, bold=True, color=NAVY, align="left")
        + label("Filtres appliqués à la requête JDBC — valeurs par défaut : TOUTES / TOUS", 316, 58, 231, 19, size=6,
                color="#718096", align="right")
    )
    header_xml = ""

    filiere_header = band("group-header", 41,
        rectangle(0, 1, 555, 21, fill=NAVY)
        + label("FILIÈRE", 8, 1, 40, 21, size=6, bold=True, color="#cfe0ee")
        + text_field("NomFiliere", 50, 1, 330, 21, size=10, bold=True, color="#ffffff")
        + text_field("CodeFiliere", 440, 1, 107, 21, size=8, bold=True, color="#cfe0ee", align="right")
        + column_header_band(COLS_R2, 22, 18), pagebreak_before=True)

    sem_header = band("group-header", 15,
        rectangle(0, 1, 555, 13, fill=LIGHT)
        + label("Semestre", 8, 1, 44, 13, size=7, bold=True, color=STEEL)
        + text_field("CodeSemestre", 54, 1, 32, 13, size=8, bold=True, color=NAVY)
        + text_field("AnneeUniversitaire", 90, 1, 72, 13, size=7, color="#2d3748")
        + label("Résultats des modules et assiduité", 300, 1, 247, 13, size=6, color="#4a5568", align="right"))

    detail = detail_band_r1(COLS_R2, 13.0)
    sem_group = (
        '<group core:element-type="relational-group" core:name="Groupe_Semestre" core:group-fields="CodeSemestre">'
        '<style:element-style/><fields><field>CodeSemestre</field></fields>'
        f'<group-header>{sem_header}</group-header>'
        f'<data-body core:element-type="group-data-body">{detail}{no_data_band("Aucun module pour ces critères.")}{details_footer_empty()}</data-body>'
        + empty_group_footer() + '</group>'
    )

    chart2 = bar_chart(0, 14, 555, 180,
        category_col="ModuleCourt", series_col="SerieUnique", value_col="TauxAbsencePct",
        value_axis_label="Taux d'absence (%)", series_colors=STEEL,
        tick_format="0.0", show_legend=False, items_label_visible=False,
        max_bar_width=24.0, label_rotation=0.0, label_font="Arial-PLAIN-7", legend_font="Arial-PLAIN-7",
        reset_group="Groupe_Filiere")
    filiere_footer_band = band("group-footer", 202,
        label("ASSIDUITÉ DE LA FILIÈRE — TAUX D'ABSENCE PAR MODULE (%)", 0, 4, 330, 10, size=6, bold=True, color=TEAL)
        + label("Abscisse : semestre et numéro de module (ex. S1_01)", 330, 4, 225, 10, size=6, color="#718096", align="right")
        + chart2)
    filiere_group = (
        '<group core:element-type="relational-group" core:name="Groupe_Filiere" core:group-fields="NomFiliere">'
        '<style:element-style/><fields><field>NomFiliere</field></fields>'
        f'<group-header>{filiere_header}</group-header>'
        f'<group-body><style:element-style/>{sem_group}</group-body>'
        f'<group-footer>{filiere_footer_band}</group-footer></group>'
    )

    footer_content = (
        rectangle(0, 0, 555, 0.6, fill="#cbd5e0")
        + label("Lecture : S5 (2026-2027) est en cours — les colonnes Examen, Finale et Taux de réussite ne sont pas calculées (n.d.) ; l'assiduité est suivie. Taux d'absence = absences / séances. Abs. exam. = nombre de notes d'examen au statut ABS.  |  Source : CampusPulse_DW, vw_FactResultatModule (JDBC).",
                0, 4, 555, 20, size=6, color="#718096", align="left", va="top")
    )
    footer_xml = f'<report-footer>{band("report-footer", 28, footer_content)}</report-footer>'

    layout = master_layout("CampusPulse_R2_Module_Assiduite", header_xml, filiere_group, footer_xml)
    params = [
        {"name": "p_filiere", "query": "Q_liste_filieres", "key": "CodeFiliere", "value": "CodeFiliere", "default": "TOUTES",
         "label": "Filière (code)"},
        {"name": "p_semestre", "query": "Q_liste_semestres", "key": "Semestre", "value": "Semestre", "default": "TOUS",
         "label": "Semestre"},
    ]
    write_prpt(path,
        title="CampusPulse — Rapport 2 — Résultats par module et assiduité",
        description="Rapport des résultats par module (CC, TP, examen, finale) et de l'assiduité par filière et semestre (JDBC SQL Server CampusPulse_DW) — paramètres p_filiere, p_semestre — données fictives.",
        footer_left="CampusPulse — données fictives, usage pédagogique uniquement",
        footer_center="Rapport 2 — Résultats par module et assiduité",
        params=params, query_name="Q_modules_assiduite",
        query=SQL_R2,
        list_queries={"Q_liste_filieres": Q_LISTE_FILIERES, "Q_liste_semestres": Q_LISTE_SEMESTRES},
        layout=layout, header_content=page_header_content, header_height=78)


def main() -> None:
    out_dir = sys.argv[1] if len(sys.argv) > 1 else r"C:\CampusPulse\05_Pentaho_Reporting"
    r1 = os.path.join(out_dir, "Rapport1_Performance_Academique.prpt")
    r2 = os.path.join(out_dir, "Rapport2_Module_Assiduite.prpt")
    build_r1(r1)
    build_r2(r2)
    print("ECRIT", r1, os.path.getsize(r1))
    print("ECRIT", r2, os.path.getsize(r2))
    # Export des requêtes SQL réellement embarquées dans les .prpt (traçabilité / audit).
    sql_dir = os.path.join(out_dir, "scripts", "sql")
    os.makedirs(sql_dir, exist_ok=True)
    header = ("-- Requête JDBC embarquée dans le fichier .prpt correspondant (générée par generer_prpt.py).\n"
              "-- Paramètres Pentaho : ${p_annee}, ${p_semestre} / ${p_filiere}, ${p_semestre} (valeurs par défaut TOUTES / TOUS).\n"
              "-- Source : CampusPulse_DW (SQL Server, JDBC). Données fictives, usage pédagogique.\n")
    with open(os.path.join(sql_dir, "rapport1_performance_academique.sql"), "w", encoding="utf-8") as f:
        f.write(header + SQL_R1 + ";\n\n-- Requêtes des listes déroulantes des paramètres\n"
                + Q_LISTE_ANNEES + ";\n\n" + Q_LISTE_SEMESTRES + ";\n")
    with open(os.path.join(sql_dir, "rapport2_module_assiduite.sql"), "w", encoding="utf-8") as f:
        f.write(header + SQL_R2 + ";\n\n-- Requêtes des listes déroulantes des paramètres\n"
                + Q_LISTE_FILIERES + ";\n\n" + Q_LISTE_SEMESTRES + ";\n")
    print("ECRIT SQL", sql_dir)


if __name__ == "__main__":
    main()
