"""Render the author-facing Markdown contract as a shareable PDF."""
import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Flowable, KeepTogether, Paragraph, Preformatted,
                               SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'challenges/CHALLENGE_AUTHOR_GUIDE.md'
OUTPUT = ROOT / 'challenges/SilverHill_Challenge_Author_Guide.pdf'
INK = colors.HexColor('#183049')
TEAL = colors.HexColor('#087f8c')
MUTED = colors.HexColor('#526274')
PALE = colors.HexColor('#f1f6fa')


def fonts():
    regular, bold, mono = ('Helvetica', 'Helvetica-Bold', 'Courier')
    windows = Path('C:/Windows/Fonts')
    if (windows / 'segoeui.ttf').is_file():
        for name, file in [('Guide', 'segoeui.ttf'), ('GuideBold', 'segoeuib.ttf'),
                           ('GuideMono', 'consola.ttf')]:
            pdfmetrics.registerFont(TTFont(name, str(windows / file)))
        pdfmetrics.registerFontFamily('Guide', normal='Guide', bold='GuideBold',
                                       italic='Guide', boldItalic='GuideBold')
        regular, bold, mono = 'Guide', 'GuideBold', 'GuideMono'
    return regular, bold, mono


REGULAR, BOLD, MONO = fonts()
STYLES = {
    'title': ParagraphStyle('title', fontName=BOLD, fontSize=25, leading=29,
                            textColor=INK, spaceAfter=13),
    'body': ParagraphStyle('body', fontName=REGULAR, fontSize=9.5, leading=13.6,
                           textColor=INK, spaceAfter=7, allowWidows=0, allowOrphans=0),
    'h2': ParagraphStyle('h2', fontName=BOLD, fontSize=15, leading=19,
                         textColor=TEAL, spaceBefore=14, spaceAfter=8, keepWithNext=True),
    'h3': ParagraphStyle('h3', fontName=BOLD, fontSize=11, leading=15,
                         textColor=INK, spaceBefore=9, spaceAfter=5, keepWithNext=True),
    'cell': ParagraphStyle('cell', fontName=REGULAR, fontSize=8.8, leading=12,
                           textColor=INK, spaceAfter=0),
    'head': ParagraphStyle('head', fontName=BOLD, fontSize=8.8, leading=12,
                           textColor=colors.white, spaceAfter=0),
    'code': ParagraphStyle('code', fontName=MONO, fontSize=7.6, leading=10.5,
                           textColor=INK, leftIndent=8, rightIndent=8,
                           borderPadding=8, backColor=PALE, spaceBefore=4, spaceAfter=9),
    'bullet': ParagraphStyle('bullet', fontName=REGULAR, fontSize=9.5, leading=13.6,
                             textColor=INK, leftIndent=11, firstLineIndent=0,
                             bulletIndent=0, spaceAfter=5),
}


def inline(value):
    value = html.escape(value)
    value = re.sub(r'`([^`]+)`', lambda match:
                   f'<font name="{MONO}" size="8.2">{match[1]}</font>', value)
    value = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', value)
    def link(match):
        url = match.group(0)
        if '/checkerlib/lib.py' in url:
            label = 'FAUST pinned checker library source'
        elif '/web/scoring/views.py' in url:
            label = 'FAUST pinned flag-ID publication source'
        else:
            label = url.replace('https://', '').rstrip('/')
        return f'<link href="{url}" color="#087f8c">{label}</link>'
    return re.sub(r'https://[^\s<>]+', link, value)


class Architecture(Flowable):
    def __init__(self, width):
        super().__init__(); self.width = width; self.height = 254

    def draw(self):
        c = self.canv
        def box(x, y, w, h, lines, fill=PALE):
            c.setFillColor(fill); c.setStrokeColor(colors.HexColor('#c9d8e3'))
            c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
            c.setFillColor(INK); c.setFont(BOLD, 9)
            for number, line in enumerate(lines):
                c.drawCentredString(x + w / 2, y + h / 2 + (len(lines)-1)*5 - number*11 - 3, line)
        def arrow(x1, y1, x2, y2):
            import math
            c.setStrokeColor(TEAL); c.setLineWidth(1.2); c.line(x1, y1, x2, y2)
            angle = math.atan2(y2-y1, x2-x1)
            for delta in (-.45, .45):
                c.line(x2, y2, x2 - 5*math.cos(angle+delta), y2 - 5*math.sin(angle+delta))
        w = self.width; unit = (w - 24) / 3
        box(0, 199, unit, 35, ['FAUST checker workers'])
        box(unit + 12, 199, unit*2 + 12, 35, ['Participant devices'])
        box(unit + 12, 142, unit*2 + 12, 35, ['WireGuard gateway'])
        arrow(unit*2 + 18, 199, unit*2 + 18, 177)
        centers = [unit/2, unit*1.5+12, unit*2.5+24]
        for x in centers:
            arrow(unit*2+18, 142, x, 103)
        box(0, 61, unit, 42, ['Per-team challenge', 'containers'])
        box(unit+12, 61, unit, 42, ['Flag submission'])
        box(unit*2+24, 61, unit, 42, ['Public scoreboard'])
        arrow(unit*.35, 199, unit*.35, 103)
        c.setFillColor(MUTED); c.setFont(REGULAR, 7.5)
        c.drawString(2, 188, 'normal application API')
        box(0, 6, w, 29, ['Private engine database'])
        arrow(centers[1], 61, centers[1], 35)
        arrow(centers[2], 61, centers[2], 35)
        c.setStrokeColor(MUTED); c.setDash(2, 2)
        c.line(0, 217, -8, 217); c.line(-8, 217, -8, 20)
        c.setDash(); arrow(-8, 20, 0, 20)
        c.setFont(REGULAR, 7.5); c.setFillColor(MUTED)
        c.drawString(0, -8, 'Separate management path: participant -> restricted SSH broker -> own container only.')


def render():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    width = A4[0] - 88
    document = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=44, rightMargin=44,
        topMargin=49, bottomMargin=43, title='SilverHill - Challenge Author Guide',
        author='SilverHill Organizers', subject='Service, checker and infrastructure integration contract')
    story = []
    lines = SOURCE.read_text(encoding='utf-8').splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1; continue
        if line.startswith('# '):
            story.append(Paragraph(inline(line[2:]), STYLES['title'])); index += 1; continue
        if line.startswith('## '):
            story.append(Paragraph(inline(line[3:]), STYLES['h2'])); index += 1; continue
        if line.startswith('### '):
            story.append(Paragraph(inline(line[4:]), STYLES['h3'])); index += 1; continue
        if line.startswith('```'):
            language = line[3:]; index += 1; block = []
            while index < len(lines) and not lines[index].startswith('```'):
                block.append(lines[index]); index += 1
            index += 1
            if language == 'architecture':
                story.append(Architecture(width)); story.append(Spacer(1, 12))
            else:
                story.append(KeepTogether([Preformatted('\n'.join(block), STYLES['code'], maxLineLength=104)]))
            continue
        if line.startswith('| '):
            rows = []
            while index < len(lines) and lines[index].startswith('| '):
                cells = [cell.strip() for cell in lines[index].strip('|').split('|')]
                if not all(re.fullmatch(r'[:\- ]+', cell) for cell in cells):
                    rows.append(cells)
                index += 1
            columns = len(rows[0])
            fractions = [.27, .73] if columns == 2 else [.18, .42, .40]
            values = [[Paragraph(inline(cell), STYLES['head' if number == 0 else 'cell'])
                       for cell in row] for number, row in enumerate(rows)]
            table = Table(values, colWidths=[width*fraction for fraction in fractions],
                          hAlign='LEFT', repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), INK),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, PALE]),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('LEFTPADDING', (0,0), (-1,-1), 8), ('RIGHTPADDING', (0,0), (-1,-1), 8),
                ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7),
                ('LINEBELOW', (0,0), (-1,0), .5, INK),
                ('LINEBELOW', (0,1), (-1,-1), .25, colors.HexColor('#dae3eb')),
            ]))
            story.extend([table, Spacer(1, 9)]); continue
        if line.startswith('- '):
            story.append(Paragraph(inline(line[2:]), STYLES['bullet'], bulletText='-'))
            index += 1; continue
        paragraph = [line]; index += 1
        while index < len(lines) and lines[index].strip() and not lines[index].startswith(('#','| ','- ','```')):
            paragraph.append(lines[index]); index += 1
        next_is_code = index+1 < len(lines) and not lines[index].strip() and lines[index+1].startswith('```')
        style = ParagraphStyle('body-before-code', parent=STYLES['body'], keepWithNext=True) if next_is_code else STYLES['body']
        story.append(Paragraph(inline(' '.join(paragraph)), style))

    def frame(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(TEAL); canvas.rect(0, A4[1]-8, A4[0], 8, fill=1, stroke=0)
        canvas.setFont(BOLD, 8); canvas.setFillColor(MUTED)
        canvas.drawString(44, A4[1]-30, 'SILVERHILL  /  CHALLENGE AUTHOR CONTRACT')
        canvas.setStrokeColor(colors.HexColor('#d7e2eb')); canvas.line(44, 31, A4[0]-44, 31)
        canvas.setFont(REGULAR, 8)
        canvas.drawString(44, 19, 'Version 1.0  |  2 November 2026  |  Author-facing')
        canvas.drawRightString(A4[0]-44, 19, str(doc.page))
        canvas.restoreState()
    document.build(story, onFirstPage=frame, onLaterPages=frame)
    print(OUTPUT)


if __name__ == '__main__':
    render()
