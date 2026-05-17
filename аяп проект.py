import sys
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QGroupBox, QFormLayout, QSpinBox,
                             QLineEdit, QPushButton, QTabWidget, QMessageBox,
                             QLabel, QFileDialog)
from PyQt5.QtCore import Qt
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.patches as patches
from docx import Document
from docx.shared import Inches
import io
from collections import defaultdict

# Классы фигур (простые)
class Square:
 def __init__(self, side_mm, color):
  self.w=side_mm
  self.h=side_mm
  self.color=color
  self.name="Квадрат"
  self.grouped=False
 def area(self): return self.w*self.h

class Rectangle:
 def __init__(self, w_mm, h_mm, color):
  self.w,self.h=w_mm,h_mm
  self.color=color
  self.name="Прямоугольник"
  self.grouped=False
 def area(self): return self.w*self.h

class Rhombus:
 def __init__(self, d1_mm, d2_mm, color):
  self.d1,self.d2=d1_mm,d2_mm
  self.color=color
  self.w=d1_mm
  self.h=d2_mm
  self.name="Ромб"
  self.grouped=False
 def area(self): return self.d1*self.d2/2.0

class RightTriangle:
 def __init__(self, a_mm, b_mm, color):
  self.a,self.b=a_mm,b_mm
  self.color=color
  self.w=a_mm
  self.h=b_mm
  self.name="Прямоугольный треугольник"
  self.grouped=False
 def area(self): return self.a*self.b/2.0

class EquilateralTriangle:
 def __init__(self, side_mm, color):
  self.side=side_mm
  self.height=int(math.ceil(side_mm*math.sqrt(3)/2.0))
  self.color=color
  self.w=side_mm
  self.h=self.height
  self.name="Равносторонний треугольник"
  self.grouped=False
 def area(self): return (math.sqrt(3)/4.0)*self.side*self.side

# Составные группы (без внутренних линий)
class GroupedShapes:
 def __init__(self, color, group_type, count):
  self.color=color
  self.group_type=group_type # 'parallelogram' or 'trapezoid'
  self.count=count
  self.w=0
  self.h=0
  self.grouped=True
  self.name=group_type
 def area(self): return 0

class ParallelogramGroup(GroupedShapes):
 def __init__(self, side, color):
  super().__init__(color, "Параллелограмм (2 треугольника)", 2)
  self.side=side
  self.h=int(math.ceil(side*math.sqrt(3)/2.0))
  self.w=side*2

class TrapezoidGroup(GroupedShapes):
 def __init__(self, side, color):
  super().__init__(color, "Трапеция (3 треугольника)", 3)
  self.side=side
  self.h=int(math.ceil(side*math.sqrt(3)/2.0))*2
  self.w=side*2

# Группировка фигур
def group_equilateral_triangles(triangles):
 tri_count=defaultdict(int)
 for t in triangles:
  tri_count[(t.side,t.color)]+=1
 groups=[]
 remaining=[]
 for (side,color),cnt in tri_count.items():
  num_trapezoids=cnt//3
  for _ in range(num_trapezoids):
   groups.append(TrapezoidGroup(side,color))
  cnt%=3
  num_parallelograms=cnt//2
  for _ in range(num_parallelograms):
   groups.append(ParallelogramGroup(side,color))
  cnt%=2
  for _ in range(cnt):
   remaining.append(EquilateralTriangle(side,color))
 return groups,remaining

def group_right_triangles(triangles):
 tri_count=defaultdict(int)
 for t in triangles:
  a,b=sorted((t.a,t.b))
  tri_count[(a,b,t.color)]+=1
 groups=[]
 remaining=[]
 for (a,b,color),cnt in tri_count.items():
  num_pairs=cnt//2
  for _ in range(num_pairs):
   rect=Rectangle(a,b,color)
   rect.name="Прямоугольник (из 2 треугольников)"
   rect.grouped=True
   groups.append(rect)
  if cnt%2==1:
   remaining.append(RightTriangle(a,b,color))
 return groups,remaining

# Упаковка
def pack_shapes(field_w, field_h, shapes):
 shapes_sorted=sorted(shapes, key=lambda s: s.area(), reverse=True)
 placements=[]
 for shape in shapes_sorted:
  placed=False
  for y in range(field_h-shape.h+1):
   for x in range(field_w-shape.w+1):
    collision=False
    for (other,ox,oy) in placements:
     if not (x+shape.w<=ox or x>=ox+other.w or y+shape.h<=oy or y>=oy+other.h):
      collision=True
      break
    if not collision:
     placements.append((shape,x,y))
     placed=True
     break
   if placed:
    break
  if not placed:
   return False,None
 return True,placements

# Отрисовка отдельных фигур
def draw_shape(ax, shape, x, y):
 if isinstance(shape, Square) or isinstance(shape, Rectangle):
  rect=patches.Rectangle((x,y), shape.w, shape.h, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(rect)
 elif isinstance(shape, Rhombus):
  verts=[(x+shape.d1/2,y), (x+shape.d1,y+shape.d2/2), (x+shape.d1/2,y+shape.d2), (x,y+shape.d2/2)]
  poly=patches.Polygon(verts, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(poly)
 elif isinstance(shape, RightTriangle):
  verts=[(x,y+shape.b), (x,y), (x+shape.a,y)]
  poly=patches.Polygon(verts, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(poly)
 elif isinstance(shape, EquilateralTriangle):
  verts=[(x+shape.side/2,y), (x,y+shape.height), (x+shape.side,y+shape.height)]
  poly=patches.Polygon(verts, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(poly)
 elif isinstance(shape, ParallelogramGroup):
  verts=[(x,y+shape.h/2), (x+shape.w/2,y), (x+shape.w,y+shape.h/2), (x+shape.w/2,y+shape.h)]
  poly=patches.Polygon(verts, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(poly)
 elif isinstance(shape, TrapezoidGroup):
  verts=[(x+shape.w/4,y), (x+3*shape.w/4,y), (x+shape.w,y+shape.h), (x,y+shape.h)]
  poly=patches.Polygon(verts, facecolor=shape.color, edgecolor='black', linewidth=1)
  ax.add_patch(poly)

# Создание легенды (отдельное окно)
def show_legend(shapes):
 legend_info={
  "Квадрат": False,
  "Прямоугольник": False,
  "Ромб": False,
  "Прямоугольный треугольник": False,
  "Равносторонний треугольник": False,
  "Прямоугольник (из 2 треугольников)": False,
  "Параллелограмм (2 треугольника)": False,
  "Трапеция (3 треугольника)": False
 }
 for s in shapes:
  if s.name in legend_info:
   if hasattr(s,'grouped') and s.grouped:
    legend_info[s.name]=True
   elif not s.grouped and s.name in legend_info:
    legend_info[s.name]=True
  else:
   legend_info[s.name]=True
 fig=Figure(figsize=(6,4), dpi=100)
 ax=fig.add_subplot(111)
 ax.axis('off')
 ax.text(0.5,0.95,"Легенда цветов и группировок", ha='center', va='center', fontsize=14, weight='bold')
 y=0.85
 color_map={
  "Квадрат": (1,0.4,0.4),
  "Прямоугольник": (0.4,1,0.4),
  "Ромб": (0.4,0.4,1),
  "Прямоугольный треугольник": (1,0.65,0),
  "Равносторонний треугольник": (0.63,0.13,0.94),
  "Прямоугольник (из 2 треугольников)": (1,0.65,0),
  "Параллелограмм (2 треугольника)": (0.63,0.13,0.94),
  "Трапеция (3 треугольника)": (0.63,0.13,0.94)
 }
 for name,shown in legend_info.items():
  if shown:
   color=color_map.get(name,(0.5,0.5,0.5))
   ax.add_patch(patches.Rectangle((0.1,y-0.04), 0.05,0.05, facecolor=color, edgecolor='black'))
   ax.text(0.2,y,name, ha='left', va='center', fontsize=10)
   y-=0.07
 ax.text(0.5,0.05,"Группировки применены автоматически для оптимальной упаковки", ha='center', va='center', fontsize=9, style='italic')
 legend_window=FigureCanvas(fig)
 legend_window.setWindowTitle("Легенда")
 legend_window.show()
 return legend_window

# Главное окно
class PackingApp(QMainWindow):
 def __init__(self):
  super().__init__()
  self.setWindowTitle("Упаковка фигур (размеры в мм)")
  self.setGeometry(100,100,1100,750)
  central=QWidget()
  self.setCentralWidget(central)
  main_layout=QVBoxLayout(central)
  size_layout=QHBoxLayout()
  size_layout.addWidget(QLabel("Ширина поля (мм):"))
  self.width_spin=QSpinBox()
  self.width_spin.setRange(10,500)
  self.width_spin.setValue(200)
  size_layout.addWidget(self.width_spin)
  size_layout.addWidget(QLabel("Высота поля (мм):"))
  self.height_spin=QSpinBox()
  self.height_spin.setRange(10,500)
  self.height_spin.setValue(200)
  size_layout.addWidget(self.height_spin)
  size_layout.addStretch()
  main_layout.addLayout(size_layout)
  self.tabs=QTabWidget()
  main_layout.addWidget(self.tabs)
  self.square_inputs=[]
  self.rect_inputs=[]
  self.rhombus_inputs=[]
  self.triangle_inputs=[]
  self.equi_inputs=[]
  self.create_square_tab()
  self.create_rect_tab()
  self.create_rhombus_tab()
  self.create_right_triangle_tab()
  self.create_equilateral_tab()
  btn_layout=QHBoxLayout()
  self.pack_btn=QPushButton("Упаковать и показать")
  self.pack_btn.clicked.connect(self.pack_and_show)
  self.save_btn=QPushButton("Сохранить в DOCX")
  self.save_btn.clicked.connect(self.save_to_docx)
  btn_layout.addWidget(self.pack_btn)
  btn_layout.addWidget(self.save_btn)
  main_layout.addLayout(btn_layout)
  self.figure=Figure(figsize=(8,6), dpi=100)
  self.canvas=FigureCanvas(self.figure)
  main_layout.addWidget(self.canvas)
  self.current_placements=None
  self.field_w=self.field_h=None
  self.legend_window=None

 def create_square_tab(self):
  tab=QWidget()
  layout=QVBoxLayout(tab)
  for i in range(3):
   gb=QGroupBox(f"Квадрат {i+1}")
   form=QFormLayout(gb)
   side=QLineEdit()
   cnt=QSpinBox()
   cnt.setRange(0,100)
   form.addRow("Сторона (мм):", side)
   form.addRow("Количество:", cnt)
   layout.addWidget(gb)
   self.square_inputs.append((side,cnt))
  self.tabs.addTab(tab,"Квадраты")

 def create_rect_tab(self):
  tab=QWidget()
  layout=QVBoxLayout(tab)
  for i in range(3):
   gb=QGroupBox(f"Прямоугольник {i+1}")
   form=QFormLayout(gb)
   w=QLineEdit()
   h=QLineEdit()
   cnt=QSpinBox()
   cnt.setRange(0,100)
   form.addRow("Ширина (мм):", w)
   form.addRow("Высота (мм):", h)
   form.addRow("Количество:", cnt)
   layout.addWidget(gb)
   self.rect_inputs.append((w,h,cnt))
  self.tabs.addTab(tab,"Прямоугольники")

 def create_rhombus_tab(self):
  tab=QWidget()
  layout=QVBoxLayout(tab)
  for i in range(3):
   gb=QGroupBox(f"Ромб {i+1}")
   form=QFormLayout(gb)
   d1=QLineEdit()
   d2=QLineEdit()
   cnt=QSpinBox()
   cnt.setRange(0,100)
   form.addRow("Диагональ 1 (мм):", d1)
   form.addRow("Диагональ 2 (мм):", d2)
   form.addRow("Количество:", cnt)
   layout.addWidget(gb)
   self.rhombus_inputs.append((d1,d2,cnt))
  self.tabs.addTab(tab,"Ромбы")

 def create_right_triangle_tab(self):
  tab=QWidget()
  layout=QVBoxLayout(tab)
  for i in range(3):
   gb=QGroupBox(f"Прямоугольный треугольник {i+1}")
   form=QFormLayout(gb)
   a=QLineEdit()
   b=QLineEdit()
   cnt=QSpinBox()
   cnt.setRange(0,100)
   form.addRow("Катет a (мм):", a)
   form.addRow("Катет b (мм):", b)
   form.addRow("Количество:", cnt)
   layout.addWidget(gb)
   self.triangle_inputs.append((a,b,cnt))
  self.tabs.addTab(tab,"Прям. треугольники")

 def create_equilateral_tab(self):
  tab=QWidget()
  layout=QVBoxLayout(tab)
  for i in range(3):
   gb=QGroupBox(f"Равносторонний треугольник {i+1}")
   form=QFormLayout(gb)
   side=QLineEdit()
   cnt=QSpinBox()
   cnt.setRange(0,100)
   form.addRow("Сторона (мм):", side)
   form.addRow("Количество:", cnt)
   layout.addWidget(gb)
   self.equi_inputs.append((side,cnt))
  self.tabs.addTab(tab,"Равност. треугольники")

 def collect_shapes(self):
  shapes=[]
  colors=[(1,0.4,0.4,0.7),(0.4,1,0.4,0.7),(0.4,0.4,1,0.7),(1,0.65,0,0.7),(0.63,0.13,0.94,0.7)]
  for side_edit,cnt_spin in self.square_inputs:
   if side_edit.text().strip():
    try:
     side=int(side_edit.text())
     if side>0:
      for _ in range(cnt_spin.value()):
       shapes.append(Square(side,colors[0]))
    except: pass
  for w_edit,h_edit,cnt_spin in self.rect_inputs:
   if w_edit.text().strip() and h_edit.text().strip():
    try:
     w=int(w_edit.text())
     h=int(h_edit.text())
     if w>0 and h>0:
      for _ in range(cnt_spin.value()):
       shapes.append(Rectangle(w,h,colors[1]))
    except: pass
  for d1_edit,d2_edit,cnt_spin in self.rhombus_inputs:
   if d1_edit.text().strip() and d2_edit.text().strip():
    try:
     d1=int(d1_edit.text())
     d2=int(d2_edit.text())
     if d1>0 and d2>0:
      for _ in range(cnt_spin.value()):
       shapes.append(Rhombus(d1,d2,colors[2]))
    except: pass
  right_triangles=[]
  for a_edit,b_edit,cnt_spin in self.triangle_inputs:
   if a_edit.text().strip() and b_edit.text().strip():
    try:
     a=int(a_edit.text())
     b=int(b_edit.text())
     if a>0 and b>0:
      for _ in range(cnt_spin.value()):
       right_triangles.append(RightTriangle(a,b,colors[3]))
    except: pass
  rect_groups,remain_tri=group_right_triangles(right_triangles)
  shapes.extend(rect_groups)
  shapes.extend(remain_tri)
  equi_triangles=[]
  for side_edit,cnt_spin in self.equi_inputs:
   if side_edit.text().strip():
    try:
     side=int(side_edit.text())
     if side>0:
      for _ in range(cnt_spin.value()):
       equi_triangles.append(EquilateralTriangle(side,colors[4]))
    except: pass
  equi_groups,remain_equi=group_equilateral_triangles(equi_triangles)
  shapes.extend(equi_groups)
  shapes.extend(remain_equi)
  return shapes

 def pack_and_show(self):
  w=self.width_spin.value()
  h=self.height_spin.value()
  shapes=self.collect_shapes()
  if not shapes:
   QMessageBox.warning(self,"Нет фигур","Введите хотя бы одну фигуру с количеством >0")
   return
  success,placements=pack_shapes(w,h,shapes)
  if not success:
   QMessageBox.critical(self,"Ошибка упаковки","Фигуры не помещаются на поле")
   return
  self.current_placements=placements
  self.field_w,self.field_h=w,h
  self.draw_result(placements,w,h)
  if self.legend_window:
   self.legend_window.close()
  self.legend_window=show_legend(shapes)

 def draw_result(self, placements, width, height):
  self.figure.clear()
  ax=self.figure.add_subplot(111)
  ax.set_xlim(0,width)
  ax.set_ylim(0,height)
  ax.set_aspect('equal')
  ax.set_title("Результат упаковки")
  ax.set_xlabel("мм")
  ax.set_ylabel("мм")
  for shape,x,y in placements:
   draw_shape(ax,shape,x,y)
  self.canvas.draw()

 def save_to_docx(self):
  if not self.current_placements:
   QMessageBox.warning(self,"Нет результата","Сначала выполните упаковку")
   return
  buf=io.BytesIO()
  self.figure.savefig(buf, format='png', dpi=150, bbox_inches='tight')
  buf.seek(0)
  file_path,_=QFileDialog.getSaveFileName(self,"Сохранить DOCX","","Word Documents (*.docx)")
  if not file_path:
   return
  doc=Document()
  doc.add_heading("Результат упаковки", level=1)
  doc.add_paragraph(f"Размер поля: {self.field_w} x {self.field_h} мм")
  doc.add_picture(buf, width=Inches(6))
  doc.save(file_path)
  QMessageBox.information(self,"Готово",f"Сохранено: {file_path}")

if __name__=="__main__":
 app=QApplication(sys.argv)
 window=PackingApp()
 window.show()
 sys.exit(app.exec_())
