# Regenerates per_image_f1.pdf, gap_closure.pdf and port_search.pdf for Part B.
# Run from anywhere: python report/figures/partb/make_figures.py
import csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({"font.size":7.5,"font.family":"DejaVu Sans","pdf.fonttype":42,
  "axes.spines.top":False,"axes.spines.right":False,"axes.linewidth":0.6})
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
R="../../../part_b/blocks_and_ports/evaluation/results/port_images.csv"
rows=list(csv.DictReader(open(R)))
imgs=["adaptive_iwpt_fig08","async_sar_adc_fig02","split_cap_sar_adc_fig01","powerline_energy_harvester_fig04","cmos_image_sensor_fig05"]
lab=["IWPT","Async\nSAR","Split-cap\nSAR","Harvester","CMOS\nsensor"]
meth=[("opencv","OpenCV","#2a7f62"),("yolo11s","YOLO11-S","#7b4fa8"),("faster_rcnn","Faster R-CNN","#d9822b"),("yolov6","YOLOv6-N","#3b6fb6"),("vote4","Vote4","#222222")]
f={(r["method"],r["image"].replace(".png","")):100*float(r["f1"]) for r in rows}
fig,ax=plt.subplots(figsize=(3.45,1.85))
w=0.16
for k,(m,n,c) in enumerate(meth):
    xs=[i+(k-2)*w for i in range(5)]
    ax.bar(xs,[f[(m,i)] for i in imgs],w,color=c,label=n,linewidth=0)
ax.set_xticks(range(5)); ax.set_xticklabels(lab)
ax.set_ylabel("Port F1 (%)"); ax.set_ylim(0,100)
ax.yaxis.grid(True,lw=0.3,alpha=0.5); ax.set_axisbelow(True)
ax.legend(ncol=5,fontsize=6,frameon=False,loc="upper center",bbox_to_anchor=(0.5,1.17),handlelength=1,columnspacing=0.8)
fig.tight_layout(pad=0.3); fig.savefig("per_image_f1.pdf")

fig,ax=plt.subplots(figsize=(3.45,1.75))
names=["YOLO11-S","Vote4","Combined","Manual boxes"]
dev=[54.30,65.04,66.58,81.02]; test=[34.51,44.09,37.59,56.48]
x=range(4)
b1=ax.bar([i-0.19 for i in x],dev,0.36,color="#246f73",label="Development (30, 5-fold)")
b2=ax.bar([i+0.19 for i in x],test,0.36,color="#d38b3c",label="Historical test (5)")
for b in list(b1)+list(b2):
    ax.text(b.get_x()+b.get_width()/2,b.get_height()+1.2,f"{b.get_height():.1f}",ha="center",fontsize=6)
for b in (b1[3],b2[3]): b.set_hatch("///"); b.set_edgecolor("white")
ax.set_xticks(list(x)); ax.set_xticklabels(names); ax.set_ylim(0,95)
ax.set_ylabel("Pooled port F1 (%)")
ax.legend(fontsize=6,frameon=False,loc="upper left")
fig.tight_layout(pad=0.3); fig.savefig("gap_closure.pdf")

fig,ax=plt.subplots(figsize=(3.45,1.45))
ax.set_xlim(0,10); ax.set_ylim(0,4.2); ax.axis("off")
ax.add_patch(Rectangle((0.4,0.4),3.6,3.2,fc="#e6f2ef",ec="#16354a",lw=1.2))
ax.text(2.2,2.0,"Predicted block",ha="center",va="center",fontsize=8,weight="bold")
for y,sup in [(2.9,True),(1.1,True)]:
    ax.plot([4.0,7.6],[y,y],color="#16354a",lw=1.6)
    ax.plot(4.0,y,"o",color="#c62828",ms=5,zorder=5)
for k in range(9): ax.plot(4.25+k*0.35,2.9,"o",color="#2a7f62",ms=2.6,zorder=6)
for y in (3.35,2.45,2.0,1.55,0.7):
    ax.annotate("",xy=(7.3,y),xytext=(4.1,y),arrowprops=dict(arrowstyle="->",color="#999999",lw=0.6,ls="--"))
ax.text(7.8,2.9,"wire: ray support\n$r(t)\\geq\\tau$ → port",fontsize=6.5,va="center")
ax.text(7.8,2.0,"no stroke:\nrejected",fontsize=6.5,va="center",color="#666666")
ax.text(5.8,3.9,"offsets $d=2\\ldots R$ along outward normal",fontsize=6.5,ha="center")
fig.tight_layout(pad=0.1); fig.savefig("port_search.pdf")

# Wu's Fig. 1 (pipeline), redrawn from the SmartArt in his report with the same four stage labels.
from matplotlib.patches import FancyBboxPatch
fig,ax=plt.subplots(figsize=(3.45,0.62))
ax.set_xlim(0,10); ax.set_ylim(0,1); ax.axis("off")
labels=["Image +\ndetections","Mask, OCR +\nline extraction","Crossings +\nnets","Ports +\ndirection"]
for k,t in enumerate(labels):
    x=0.1+k*2.5
    ax.add_patch(FancyBboxPatch((x,0.12),2.0,0.76,boxstyle="round,pad=0.02,rounding_size=0.08",fc="#e6f2ef",ec="#16354a",lw=0.8))
    ax.text(x+1.0,0.5,t,ha="center",va="center",fontsize=6.5)
    if k<3: ax.annotate("",xy=(x+2.48,0.5),xytext=(x+2.08,0.5),arrowprops=dict(arrowstyle="->",lw=0.8,color="#16354a"))
fig.tight_layout(pad=0.05); fig.savefig("wu_pipeline.pdf")
