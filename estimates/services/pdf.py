"""Формирование PDF в памяти (без общих временных файлов)."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..models import Category

FONTS = Path(__file__).resolve().parent.parent / "fonts"
pdfmetrics.registerFont(TTFont("DejaVu", FONTS / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONTS / "DejaVuSans-Bold.ttf"))

TEXT = ParagraphStyle("text", fontName="DejaVu", fontSize=8, leading=10)
HEAD = ParagraphStyle("head", fontName="DejaVu-Bold", fontSize=11, leading=14, spaceBefore=10,
                      spaceAfter=6)


def _money(value):
    return f"{value:,.2f}".replace(",", " ")


def render_pdf(estimate) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=f"Смета №{estimate.pk}")
    date = timezone.localtime(estimate.created_at).strftime("%d.%m.%Y")
    story = [
        Paragraph(escape(settings.COMPANY_NAME), HEAD),
        Paragraph(escape(settings.COMPANY_CONTACTS), TEXT),
        Paragraph(f"Смета №{estimate.pk} от {date}", HEAD),
    ]
    if estimate.customer:
        story.append(Paragraph(f"Клиент: {escape(estimate.customer)}", TEXT))

    lines = list(estimate.lines.all())
    for category in Category:
        section = [line for line in lines if line.category == category]
        if not section:
            continue
        rows = [["Наименование", "Ед.", "Кол-во", "Цена", "Сумма"]]
        rows += [
            [Paragraph(escape(x.name), TEXT), x.unit, f"{x.quantity.normalize():f}",
             _money(x.price), _money(x.amount)]
            for x in section
        ]
        table = Table(rows, colWidths=[8 * cm, 1.5 * cm, 1.7 * cm, 2.4 * cm, 2.6 * cm],
                      repeatRows=1)
        table.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, -1), "DejaVu", 8),
            ("FONT", (0, 0), (-1, 0), "DejaVu-Bold", 8),
            ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        story += [Paragraph(category.label, HEAD), table]

    story += [
        Spacer(1, cm),
        Paragraph(f"Доставка: {_money(estimate.delivery)} руб.", TEXT),
        Paragraph(f"Скидка: {_money(estimate.discount)} руб.", TEXT),
        Paragraph(f"Итого к оплате: {_money(estimate.total)} руб.", HEAD),
    ]
    doc.build(story)
    return buffer.getvalue()
