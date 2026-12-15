from pathlib import Path
import re, html
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether

root=Path(__file__).resolve().parents[1]
docs=root/'docs'
styles=getSampleStyleSheet()
styles['BodyText'].fontSize=10
styles['BodyText'].leading=14
styles['Heading1'].textColor=colors.HexColor('#006d6a')
styles['Heading1'].fontSize=21
styles['Heading1'].leading=25
styles.add(ParagraphStyle('Head',parent=styles['Normal'],fontSize=9,leading=14,textColor=colors.HexColor('#006d6a')))
styles.add(ParagraphStyle('Cell',parent=styles['Normal'],fontSize=8,leading=10))
styles.add(ParagraphStyle('Cover',parent=styles['Heading1'],fontSize=47,leading=54))
styles.add(ParagraphStyle('Caption',parent=styles['Normal'],fontSize=9,leading=12,alignment=1))
book=[]
def markup(s):
    s=s.replace('₹','INR ').replace('Δ','delta ').replace('η','eta').replace('Σ','sum ').replace('→',' to ').replace('₀','0').replace('–','-').replace('—','-')
    s=html.escape(s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',s)
    s=re.sub(r'\[([^]]+)\]\((https?://[^)]+)\)',r'<a href="\2" color="#006d6a">\1</a>',s)
    s=re.sub(r'\[([^]]+)\]\(\.\./([^)]+)\)',r'<a href="https://github.com/iamprince3/SORTIVA/blob/main/\2" color="#006d6a">\1</a>',s)
    return s
def put(s,style='BodyText'):
    book.append(Paragraph(markup(s),styles[style]))
def heading(s,n):
    put('SORTIVA / ENGINEERING RESEARCH / '+n,'Head')
    put(s,'Heading1')
def table(lines):
    rows=[[Paragraph(markup(x.strip()),styles['Cell']) for x in line.strip().strip('|').split('|')] for line in lines if not re.match(r'^\s*\|[- :|]+\|\s*$',line)]
    if not rows:return
    n=len(rows[0]); widths=[160,334] if n==2 else [494/n]*n
    t=Table(rows,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcefee')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#b1cccc')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    book.extend([t,Spacer(1,9)])

lines=(docs/'engineering-manual.md').read_text(encoding='utf-8-sig').splitlines()
sections=[line[3:] for line in lines if line.startswith('## ')]
put('INDUSTRIAL CONTROL ROOM / RESEARCH EVIDENCE','Head')
book.append(Spacer(1,85));put('SORTIVA','Cover')
put('Warehouse fleet simulation, traffic recovery and energy-aware logistics analysis','Heading1')
put('Prince Kumar | Electrical Engineering','Head')
book.append(Spacer(1,38));put('Table of contents','Heading1')
for i,s in enumerate(sections,1):put(f'{i:02d}   {s}')
put('Annex   Research figures')
book.append(Spacer(1,23))
put('The report documents a software research simulator. It does not claim physical commissioning, live PLC integration or industrial certification.')
n=0;i=1
while i<len(lines):
    line=lines[i]
    if line.startswith('## '):
        n+=1;book.append(PageBreak());heading(line[3:],f'{n:02d}')
    elif line.startswith('|'):
        j=i
        while i<len(lines) and lines[i].startswith('|'):i+=1
        table(lines[j:i]); continue
    elif n and line.strip():put(line)
    i+=1
graphs=sorted((root/'media'/'research-graphs').glob('*.png'))
for i,path in enumerate(graphs):
    if i%2==0:
        book.append(PageBreak());heading('Research figures' + (' (continued)' if i else ''),'ANNEX')
    book.append(KeepTogether([Image(str(path),width=429,height=245),Paragraph(f'Figure {i+1}. '+path.stem[3:].replace('-',' ')+'.',styles['Caption']),Spacer(1,9)]))
def footer(c,d):
    c.setStrokeColor(colors.HexColor('#97bdba'));c.line(51,42,544,42)
    c.setFillColor(colors.HexColor('#39676b'));c.setFont('Helvetica',9);c.drawString(51,27,'SORTIVA | Industrial Control Room')
    c.drawRightString(544,27,str(d.page))
d=SimpleDocTemplate(str(docs/'SORTIVA_Engineering_Report.pdf'),pagesize=A4,leftMargin=50,rightMargin=50,topMargin=48,bottomMargin=54,title='SORTIVA Engineering Report',author='Prince Kumar')
d.build(book,onFirstPage=footer,onLaterPages=footer)
