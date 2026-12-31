from pathlib import Path
import pandas as pd
from finance import load_segments, exposure_table
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
p=Path(__file__).parent
d=load_segments()
t=exposure_table(d)
historical=d.groupby("segment").lifetime_value.median()
observed=d.groupby("segment").lifetime_value.count()
W,H=A4
c=canvas.Canvas(str(p/"Group98_Financial_Impact.pdf"),pagesize=A4)
navy="#162940"; blue="#2469A8"; teal="#087F8C"; grey="#526477"; pale="#EEF4F8"
def text(x,y,s,size=10,color=navy,bold=False):
 c.setFillColor(HexColor(color)); c.setFont("Helvetica-Bold" if bold else "Helvetica",size); c.drawString(x,y,str(s))
def para(s,y,width=505,size=10):
 for line in simpleSplit(s,"Helvetica",size,width):
  text(45,y,line,size,grey); y-=14
 return y-8
def head(n,title):
 c.setFillColor(HexColor(navy)); c.rect(0,H-105,W,105,fill=1,stroke=0)
 text(45,H-35,"GROUP 98  /  ACDC  /  DELIVERABLE 2",10,"#A6DDE2",True)
 text(45,H-72,title,22,"#FFFFFF",True)
def foot(n):
 text(45,28,"Financial impact  |  Conditional analysis",9,grey)
 text(W-65,28,f"{n} / 2",9,grey)
 c.showPage()
head(1,"Revenue exposure by segment")
y=H-130
y=para("Decision question: where might a retention pilot be worth investigating? The merged solution contains 15,002 members. The table uses only those active at the 2023 extraction date.",y)
text(45,y,"Active members and historical monthly value",14,navy,True); y-=24
text(45,y,"Segment",9,grey,True); text(232,y,"Active",9,grey,True); text(289,y,"Value known",9,grey,True); text(369,y,"Median / mo",9,grey,True); text(452,y,"Sum / mo*",9,grey,True); y-=18
for _,r in t.iterrows():
 c.setFillColor(HexColor(pale)); c.rect(42,y-5,510,20,fill=1,stroke=0)
 text(45,y,str(int(r.segment))+"  "+r.segment_name,9)
 text(232,y,f"{r.active_members:,}",9); text(289,y,f"{r.observed_value_members:,}",9)
 text(369,y,f"€{r.median_monthly_value:,.0f}",9); text(452,y,f"€{r.observed_monthly_proxy:,.0f}",9); y-=23
y-=5
y=para("* Sum of individual historical revenue-per-month rates among active members with known values. Missing values are excluded. This is a proxy for exposure, not a forecast of revenue saved.",y)
text(45,y,"Why investigate sleeping members?",14,navy,True); y-=22
r=t[t.segment_name=="Sleeping members"].iloc[0]
y=para(f"The final sleeping segment includes {r.active_members:,} active members. Their median utilisation is {r.median_utilization:.1%}; their median observed monthly value is €{r.median_monthly_value:,.0f}. A pilot could ask about barriers to attendance and measure subsequent renewals. Low usage alone does not establish future cancellation.",y)
y-=3
text(45,y,"Historical lifetime revenue",14,navy,True); y-=20
y=para("The source lifetime_value is total revenue over the membership. Median observed lifetime revenue by segment is shown below. This is a realised historical proxy for customer value. Future CLV requires retention, cost and discount assumptions that are unavailable.",y)
for seg in range(1,8):
 x=45+(seg-1)*72
 text(x,y,f"S{seg}",9,grey,True)
 v=historical.loc[seg]
 text(x,y-15,f"€{v:,.0f}" if pd.notna(v) else "N/A",9,blue,True)
y-=35
para("Source: Main_Notebook.ipynb, final merged export; original dataset definition in project guidelines §8.2. Values use observed records and may differ from imputed clustering profiles.",y,size=9)
foot(1)
head(2,"Conditional return and decision")
y=H-130
text(45,y,"From observed exposure to break-even",14,navy,True); y-=23
y=para("Let S be the sum of observed monthly value rates for active members in a segment, T the additional months, m the contribution margin, C the intervention cost and u the incremental retention fraction compared with no intervention.",y)
for line in ["Incremental revenue = S × T × u","Net benefit = S × T × u × m − C","ROI = net benefit / C","Break-even u = C / (S × T × m)"]:
 text(55,y,line,11,blue,True); y-=21
y-=3
y=para("The model assumes retained members have the same average value as the observed group and generate it for T additional months. It excludes members with missing values. If break-even exceeds 100%, the intervention cannot break even under these assumptions.",y)
text(45,y,"Sensitivity for sleeping members",14,navy,True); y-=20
y=para("Gross revenue per additional month at hypothetical incremental retention levels. The range is mathematical and carries no probability estimate. Variable costs are excluded.",y,size=9)
S=r.observed_monthly_proxy
for u in [0,.25,.5,.75,1]:
 text(45,y,f"{u:.0%}",9,grey)
 c.setFillColor(HexColor(teal)); c.rect(88,y-2,260*u,10,fill=1,stroke=0)
 text(360,y,f"€{S*u:,.0f}",9,navy); y-=18
y-=7
text(45,y,"Decision and evidence needed",14,navy,True); y-=22
y=para("Obtain a documented intervention cost and margin from finance. Set the follow-up period to match the renewal cycle. Randomly assign eligible members to outreach or usual practice and estimate the difference in renewal rates with uncertainty. Compare that estimate with break-even before scaling.",y)
y=para("Historical value may differ from future prices and realised retention duration. No campaign effect, margin or cost is measured in this dataset, so a forecast ROI cannot be established. The accompanying notebook accepts documented inputs for conditional estimates.",y)
para("Methods: World Bank DIME, Randomized Control Trials (dimewiki.worldbank.org/Randomized_Control_Trials); HM Treasury, The Green Book, sensitivity analysis (gov.uk/government/publications/the-green-book--2).",y,size=8)
foot(2)
c.save()
