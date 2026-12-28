"""Draw XZ sections from the archived solids. Requires CadQuery and Matplotlib."""
from pathlib import Path
import cadquery as cq
from OCP.BRepTools import BRepTools_WireExplorer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib import rcParams
rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':'#1d2835'})
INK='#283846'
RED='#c14226'
BLUE='#2b60af'
GREY='#c5cbd0'
PAPER='#faf9f5'


def section(ax, shape, color, edge=INK):
    cut=cq.Workplane("XZ").newObject([shape]).section(0).val()
    for f in cut.Faces():
        for w in [f.outerWire(),*f.innerWires()]:
            explorer=BRepTools_WireExplorer(w.wrapped)
            points=[]
            while explorer.More():
                p=cq.Vertex(explorer.CurrentVertex()).Center()
                points.append((p.x,p.z))
                explorer.Next()
            ax.add_patch(Polygon(points,facecolor=color if w.isSame(f.outerWire()) else PAPER,
                                 edgecolor=edge,linewidth=.8))
    ax.set_aspect('equal')
    ax.axis('off')


def note(fig,x,y,msg,sz=10,color=INK):
    fig.text(x,y,msg,color=color,fontsize=sz,family='DejaVu Sans Mono')


def finish(fig):
    fig.savefig(Path(__file__).with_name('section.png'),dpi=170,facecolor=PAPER)

from socket_study import load_parts,design
parts=load_parts()
plate,post=parts[:2]
old,stand,pad=parts[9:12]
tube,root,tip=design()
fig=plt.figure(figsize=(10.3,6.15))
note(fig,.045,.937,'CERBERUS     /     ARM 01                              SECTION Y = 0 mm',10,BLUE)
fig.text(.045,.847,'Where the tube meets the airframe',size=21,family='DejaVu Serif')
for j,(title,span) in enumerate([('A    HUB', (79,151)),('B    MOTOR', (411,483))]):
    x=.17+.42*j
    note(fig,x,.763,title)
    for row in range(2):
        y=.444-.326*row
        ax=fig.add_axes([x,y,.37,.298])
        ax.set(xlim=span,ylim=(49,94))
        if j==0:
            section(ax,plate,GREY)
            section(ax,post,GREY)
        else:
            section(ax,pad,GREY)
            if row==0: section(ax,stand,GREY)
        if row==0:
            section(ax,old,INK)
            for other in ([plate,post] if j==0 else [stand]):
                section(ax,old.intersect(other),RED,RED)
        else:
            section(ax,root if j==0 else tip,BLUE)
            section(ax,tube,INK)
        ax.plot(span,[67,67],color='#838b93',lw=.65,dashes=(6,4,1,4))
note(fig,.045,.565,'AS DRAWN',10,RED)
note(fig,.045,.243,'TRIAL',10,BLUE)
note(fig,.045,.048,'Red = tube overlap     Blue = proposed sleeves     Equal scales, middle span omitted',9)
finish(fig)
