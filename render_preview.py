"""Generate a portfolio preview of the verified aggregate values (not a Superset screenshot)."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parent
O=ROOT/'outputs';A=ROOT/'assets';A.mkdir(exist_ok=True)
S=pd.read_csv(O/'portfolio_summary.csv').iloc[0]
M=pd.read_csv(O/'monthly_monitor.csv')
R=pd.read_csv(O/'risk_by_stage.csv')
L=pd.read_csv(O/'risk_by_limit.csv')
F=pd.read_csv(O/'roll_matrix.csv')
fig=plt.figure(figsize=(15,11),facecolor='#fcf1f6',dpi=150)
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':'#302836','axes.labelcolor':'#604858','xtick.color':'#6b5665','ytick.color':'#6b5665','axes.edgecolor':'#eddbe4','font.size':11})
fig.text(.052,.963,'CREDIT RISK / PORTFOLIO MONITOR',fontsize=25,fontweight='bold',color='#39293a')
fig.text(.052,.934,'30,000 card clients · Taiwan · Apr–Sep 2005 · Apache Superset case study',fontsize=12,color='#78596e')
def card(x,y,w,h,lab,val,sub):
 fig.patches.append(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.005,rounding_size=0.012',facecolor='#fff',edgecolor='none',transform=fig.transFigure,zorder=-1))
 fig.text(x+.014,y+h-.023,lab,fontsize=11,color='#78596e',fontweight='medium')
 fig.text(x+.014,y+.035,val,fontsize=23,color='#9f2e6a',fontweight='bold')
 fig.text(x+.014,y+.014,sub,fontsize=9,color='#806977')
vals=[('CLIENTS',f"{int(S.clients):,}",'September snapshot'),('OBSERVED DEFAULT',f'{S.next_month_defaults/S.clients:.2%}','Following-month outcome'),('SEP · 1+ DELAY',f'{S.september_late_1plus/S.clients:.2%}','Positive status code'),('SEP · 2+ DELAY',f'{S.september_late_2plus/S.clients:.2%}','≥2 months'),('BILL BALANCE',f'NT$ {S.positive_bill_ntd/1e9:.2f}B','Positive statement proxy'),('2+ BILL SHARE',f'{S.late_2plus_bill_ntd/S.positive_bill_ntd:.2%}','Not EAD / loss')]
for n,(lab,val,sub) in enumerate(vals):card(.055+(n%3)*.305,.82-(n//3)*.105,.285,.09,lab,val,sub)
def panel(pos,title):
 ax=fig.add_axes(pos,facecolor='#fff')
 ax.set_title(title,loc='left',pad=13,fontweight='bold',fontsize=13)
 for side in ['top','right']:ax.spines[side].set_visible(False)
 ax.grid(axis='y',color='#f1e4ed',lw=.8);ax.set_axisbelow(True)
 return ax
ax=panel([.07,.395,.416,.265],'01  /  Delinquency trend')
x=np.arange(len(M))
for col,label,c in [('late_1plus','1+ months','#C43478'),('late_2plus','2+ months','#8552AC'),('late_3plus','3+ months','#4A355C')]:
 ax.plot(x,M[col]/M.clients*100,label=label,color=c,marker='o',lw=2.3)
ax.set_xticks(x,['Apr','May','Jun','Jul','Aug','Sep']);ax.set_ylim(0,26);ax.set_ylabel('% clients');ax.legend(loc='upper left',frameon=False,fontsize=10,ncol=3)
ax=panel([.57,.395,.365,.265],'02  /  Default by September stage')
rates=R.defaults/R.clients*100
bars=ax.bar(['≤0','1 mo','2 mo','3+ mo'],rates,color=['#E3B1CF','#D97FAA','#C44E90','#8F326E'],width=.65)
ax.set_ylim(0,85);ax.set_ylabel('% observed defaults')
for bar,v in zip(bars,rates):ax.text(bar.get_x()+bar.get_width()/2,v+2,f'{v:.1f}%',ha='center',fontweight='bold',fontsize=10)
ax=panel([.07,.105,.416,.218],'03  /  Pooled roll rate · five month transitions')
G=F.groupby(['from_stage_id','to_stage_id'])[['transitions','from_clients']].sum().reset_index();G['rate']=100*G.transitions/G.from_clients
mat=G.pivot(index='from_stage_id',columns='to_stage_id',values='rate').reindex(index=range(4),columns=range(4)).fillna(0).to_numpy()
im=ax.imshow(mat,cmap='RdPu',vmin=0,vmax=100,aspect='auto')
ax.grid(False);ax.set_xticks(range(4),['≤0','1 mo','2 mo','3+ mo']);ax.set_yticks(range(4),['≤0','1 mo','2 mo','3+ mo']);ax.set_xlabel('Next stage');ax.set_ylabel('Previous stage')
for u in range(4):
 for v in range(4): ax.text(v,u,f'{mat[u,v]:.1f}%',ha='center',va='center',color='white' if mat[u,v]>53 else '#473547',fontweight='bold',fontsize=11)
ax=panel([.57,.105,.365,.218],'04  /  Defaults by credit limit')
vals=L.defaults
b=ax.bar(['<50k','50–149k','150–299k','≥300k'],vals,color='#C44E90',width=.65)
ax.set_ylim(0,max(vals)*1.22);ax.set_ylabel('Observed defaults')
for bar,v in zip(b,vals):ax.text(bar.get_x()+bar.get_width()/2,v+55,f'{v:,}',ha='center',fontweight='bold',fontsize=10)
fig.text(.055,.035,'Source: UCI Default of Credit Card Clients (CC BY 4.0). Static preview from verified warehouse data, not a Superset screenshot.',fontsize=9,color='#806977')
fig.text(.055,.018,'Roll matrix: 1-month source cohort = 34 transitions; interpret cautiously. Statement balance is a proxy, not EAD. No causal claims.',fontsize=9,color='#806977')
fig.savefig(A/'risk-preview.png',dpi=150,bbox_inches='tight',facecolor=fig.get_facecolor())
print(A/'risk-preview.png')
