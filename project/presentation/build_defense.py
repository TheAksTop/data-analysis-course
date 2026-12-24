"""Build editable slides and matching PDF from verified figures. Run after analysis.py."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
W, H = 13.3333, 7.5
SCALE = 72
INK="#18293B"; MUTED="#52647A"; TEAL="#147D80"; AMBER="#D97706"
BG="#F5F8FA"; WHITE="#FFFFFF"; LINE="#DCE5EC"; LIGHT="#DCEEF0"
SLIDES = [
    ("01", "Основы анализа данных", "Сумма ипотеки и доля отказов"),
    ("02", "Данные и метрика", "Что и как считаем"),
    ("03", "Основной результат", "Первая группа выделяется"),
    ("04", "Устойчивость", "Проверяем два решения анализа"),
    ("05", "SQL и pandas", "Одна метрика, две реализации"),
    ("06", "Вывод", "Связь наблюдается, причина не доказана"),
]

font_dir = Path("/usr/share/fonts/truetype/dejavu")
if font_dir.exists():
    pdfmetrics.registerFont(TTFont("DejaVu",str(font_dir/"DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuBold",str(font_dir/"DejaVuSans-Bold.ttf")))
else:
    raise RuntimeError("Для сборки PDF нужен DejaVu Sans (обычно установлен на Linux); готовый PDF включён.")

prs=Presentation()
prs.slide_width,prs.slide_height=Inches(W),Inches(H)
pdf=canvas.Canvas(str(ROOT/"presentation"/"defense.pdf"),pagesize=(W*SCALE,H*SCALE))
pdf.setTitle("Сумма ипотеки и доля отказов | HMDA")
pdf.setAuthor("Учебный проект")
blank=prs.slide_layouts[6]
def rgb(h): return RGBColor.from_string(h[1:])

class Page:
    def __init__(self, number, eyebrow, title=None, cover=False):
        self.s=prs.slides.add_slide(blank); self.num=number
        self.rect(0,0,W,H,INK if cover else BG)
        self.rect(.5,.45,.07,.38,AMBER if cover else TEAL)
        self.text(.72,.44,11.75,.38,eyebrow.upper(),13,WHITE if cover else TEAL,True)
        if title: self.text(.72,1.0,12,.67,title,31,INK,True)
        if not cover:
            self.rect(.72,6.98,11.9,.015,LINE)
            self.text(.72,7.08,11.1,.23,"HMDA 2023  /  округ Колумбия  /  покупка жилья",10,MUTED)
            self.text(12.05,7.08,.55,.24,f"{number} / 06",10,MUTED,align="right")
    def rect(self,x,y,w,h,fill):
        shape=self.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid(); shape.fill.fore_color.rgb=rgb(fill); shape.line.fill.background()
        pdf.setFillColor(HexColor(fill)); pdf.rect(x*SCALE,(H-y-h)*SCALE,w*SCALE,h*SCALE,stroke=0,fill=1)
    def text(self,x,y,w,h,txt,size,color=INK,bold=False,align="left"):
        box=self.s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame=box.text_frame; frame.clear(); frame.word_wrap=False
        frame.margin_left=frame.margin_right=frame.margin_top=frame.margin_bottom=0
        frame.vertical_anchor=MSO_ANCHOR.TOP
        lines=txt.split("\n")
        for i,line in enumerate(lines):
            p=frame.paragraphs[0] if i==0 else frame.add_paragraph()
            p.alignment={"left": PP_ALIGN.LEFT,"center": PP_ALIGN.CENTER,"right": PP_ALIGN.RIGHT}[align]
            p.space_after=Pt(0); p.space_before=Pt(0)
            p.line_spacing=1.07
            r=p.add_run();r.text=line;r.font.name="DejaVu Sans";r.font.size=Pt(size)
            r.font.bold=bold;r.font.color.rgb=rgb(color)
        font="DejaVuBold" if bold else "DejaVu"
        pdf.setFont(font,size); pdf.setFillColor(HexColor(color))
        for i,line in enumerate(lines):
            width=pdfmetrics.stringWidth(line,font,size)
            if width>w*SCALE+1:
                raise ValueError(f"Text too wide on slide {self.num}: {line!r}: {width:.1f} > {w*SCALE:.1f}")
            cy=(H-y)*SCALE-size*.87-i*size*1.17
            if align=="right": pdf.drawRightString((x+w)*SCALE,cy,line)
            elif align=="center": pdf.drawCentredString((x+w/2)*SCALE,cy,line)
            else: pdf.drawString(x*SCALE,cy,line)
    def image(self,x,y,w,h,filename):
        p=ROOT/filename
        with Image.open(p) as im: iw,ih=im.size
        k=min(w/iw,h/ih);dw,dh=iw*k,ih*k
        xx,yy=x+(w-dw)/2,y+(h-dh)/2
        self.s.shapes.add_picture(str(p), Inches(xx), Inches(yy), width=Inches(dw),height=Inches(dh))
        pdf.drawImage(str(p),xx*SCALE,(H-yy-dh)*SCALE,dw*SCALE,dh*SCALE)
    def finish(self): pdf.showPage()

p=Page("01","HMDA / исследовательский анализ",cover=True)
p.text(.72,1.42,12,1.95,"Сумма ипотеки\nи доля отказов",50,WHITE,True)
p.text(.75,3.72,11.9,1.1,"Как различается доля отказов между\nдиапазонами суммы ипотечной записи?",25,"#BFE3E4")
p.rect(.75,5.29,11.83,.018,"#426078")
p.text(.75,5.61,8.4,.49,"HMDA 2023  ·  округ Колумбия  ·  6 830 решений",18,WHITE,True)
p.text(.75,6.32,11.2,.48,"Описательный анализ • CFPB/FFIEC",14,"#C7D5E0")
p.finish()

p=Page("02","Данные и метрика","Что и как считаем")
for i,(big,lab) in enumerate([("6 830","записей"),("5 956","выдано"),("183","одобрено, не принято"),("691","отказано")]):
    x=.72+i*3.03
    p.rect(x,1.9,2.84,1.27,WHITE)
    p.rect(x,1.9,.07,1.27,TEAL if i<3 else AMBER)
    p.text(x+.17,2.05,2.5,.53,big,30,INK,True)
    p.text(x+.17,2.68,2.52,.3,lab,12,MUTED)
p.rect(.72,3.46,11.9,1.32,LIGHT)
p.text(.96,3.62,11.42,.45,"Доля отказов = отказы / все решения в группе × 100%",23,TEAL,True)
p.text(.96,4.23,11.42,.3,"Включены исходы 1, 2, 3; отзыв и неполнота исключены.",15,INK)
p.text(.72,5.13,11.8,.45,"Проверка: ключи уникальны, сумма заполнена и > 0.",18,INK,True)
p.text(.72,5.65,11.8,.3,"342 пропуска дохода сохранены: доход не входит в показатель.",16,MUTED)
p.text(.72,6.15,11.8,.33,"Одна строка — опубликованная запись, не уникальный заёмщик.",16,MUTED)
p.finish()

p=Page("03","Основной результат","Первая группа выделяется")
p.image(.55,1.68,9.0,5.12,"images/01_denial_by_amount.png")
p.rect(9.65,2.0,2.97,3.62,WHITE)
p.text(9.93,2.26,2.43,.45,"13,66 п.п.",25,AMBER,True)
p.text(9.93,2.94,2.43,.88,"разница между\nкрайними\nгруппами",16,INK,True)
p.rect(9.93,4.13,2.34,.016,LINE)
p.text(9.93,4.43,2.4,.47,"10,12%",24,TEAL,True)
p.text(9.93,5.0,2.4,.3,"доля в целом",15,MUTED)
p.finish()

p=Page("04","Устойчивость","Проверяем два решения анализа")
p.image(.60,1.63,12.1,4.55,"images/02_sensitivity.png")
p.rect(.72,6.12,11.9,.58,LIGHT)
p.text(.97,6.26,11.38,.28,"Низкий диапазон выделяется; строгий порядок высоких сумм неустойчив.",15,TEAL,True)
p.finish()

p=Page("05","SQL и pandas","Одна метрика, две реализации")
p.rect(.72,1.92,7.21,4.48,WHITE)
headers=["Сумма, тыс. USD","N","Отказы","Доля"]
xs=[.93,3.80,4.98,6.27];ws=[2.69,1.03,1.15,1.35]
for x,w,head in zip(xs,ws,headers): p.text(x,2.15,w,.30,head,14,MUTED,True)
for i,row in enumerate([("≤250","1 024","211","20,61%"),("250–500","2 299","215","9,35%"),("500–750","1 751","143","8,17%"),(">750","1 756","122","6,95%")]):
    yy=2.74+.72*i
    p.rect(.93,yy-.09,6.77,.014,LINE)
    for x,w,v in zip(xs,ws,row):p.text(x,yy+.04,w,.35,v,18,INK,True)
p.rect(8.22,1.92,4.4,4.48,LIGHT)
p.text(8.49,2.15,3.88,.52,"Совпадение 4/4",25,TEAL,True)
p.text(8.49,2.93,3.88,.49,"COUNT = знаменатель",17,INK,True)
p.text(8.49,3.5,3.88,.49,"SUM = числитель",17,INK,True)
p.text(8.49,4.07,3.88,.49,"GROUP BY = диапазоны",17,INK,True)
p.text(8.49,4.94,3.88,.44,"0,00 п.п.",25,TEAL,True)
p.text(8.49,5.55,3.88,.34,"максимальная разница",14,MUTED)
p.finish()

p=Page("06","Вывод","Связь наблюдается, причина не доказана")
p.rect(.72,1.9,11.9,1.25,INK)
p.text(.97,2.10,11.40,.40,"Малые суммы: доля отказов заметно выше.",24,WHITE,True)
p.text(.97,2.63,11.40,.28,"Результат устойчив в двух проверках на данном срезе.",16,"#BFE3E4")
p.rect(.72,3.45,5.82,2.14,WHITE)
p.text(.95,3.68,5.38,.39,"Ограничение",21,TEAL,True)
p.text(.95,4.22,5.38,1.02,"Не учитывались доход, тип продукта,\nразный состав заявок и организаций.\nЭто не причинный результат.",16,MUTED)
p.rect(6.81,3.45,5.81,2.14,WHITE)
p.text(7.04,3.68,5.33,.39,"Следующий шаг",21,TEAL,True)
p.text(7.04,4.22,5.33,1.02,"Сравнить доли внутри доходных групп\nи типов продукта. Снова проверить\nдостаточность числа наблюдений.",16,MUTED)
p.text(.72,5.91,11.9,.34,"Формат: индивидуальный. Проект подготовлен с помощью ИИ.",15,INK,True)
p.text(.72,6.32,11.9,.3,"Данные и вычисления включены для воспроизведения результата.",14,MUTED)
p.finish()

pdf.save()
prs.save(str(ROOT/"presentation"/"defense.pptx"))
print("Готово: defense.pptx и defense.pdf")
