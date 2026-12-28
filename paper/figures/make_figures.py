import csv, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.titlesize":11,"axes.labelsize":9})
OUT="/home/hatch/workspace/sia-lab/paper/figures/"
INK="#111111"; ACC="#0b5fa5"; ACC2="#c55302"; GREY="#666666"; LIGHT="#eef3f7"

# Fig1 architecture
fig,ax=plt.subplots(figsize=(10,5.6)); ax.set_xlim(0,10); ax.set_ylim(0,5.6); ax.axis("off")
def box(x,y,w,h,title,body,fc="white",ec=INK,tc=INK):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.04,rounding_size=0.12",fc=fc,ec=ec,lw=1.2))
    ax.text(x+w/2,y+h-0.30 if body else y+h/2,title,ha="center",va="center",fontsize=10,weight="bold",color=tc)
    ax.text(x+w/2,y+(h-0.62)/2,body,ha="center",va="center",fontsize=8,color=tc,linespacing=1.35)
def arrow(x1,y1,x2,y2):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=13,color=GREY,lw=1.2,shrinkA=2,shrinkB=2))
box(2.6,4.55,4.8,0.85,"Host agent — the scientist","objectives · hypotheses · method · interpretation · decisions",fc=INK,ec=INK,tc="white")
box(0.25,3.35,2.25,0.8,"Python SDK","","white"); box(2.65,3.35,2.25,0.8,"CLI","","white")
box(5.1,3.35,2.25,0.8,"MCP (stdio)","","white"); box(7.55,3.35,2.2,0.8,"REST / OpenAPI","","white")
for cx in [1.37,3.77,6.22,8.65]: arrow(5,4.55,cx,4.18)
box(1.6,2.45,6.8,0.68,"Sia Research Protocol (SRP) 1.0 — 23 operations","capabilities · tools · graph · evidence · artifacts · validation",fc=LIGHT,ec=ACC)
for cx in [1.37,3.77,6.22,8.65]: arrow(cx,3.35,5,3.16)
box(0.25,1.15,3.0,1.05,"50 engines · 202 tools","statistics · meta-analysis · causal\ntime series · Sobol · discovery\npublishing · security · hardware")
box(3.5,1.15,3.0,1.05,"37 skills · 29 prompts","16 domain packs\n8 examples · 6 demonstrations\noptional, composable guidance")
box(6.75,1.15,3.0,1.05,"Workspace & provenance","evidence · hashes · sealed evaluation\nRO-Crate / PROV export\ncheckpoints · campaign budgets")
for cx in [1.75,5,8.25]: arrow(5,2.45,cx,2.23)
box(1.6,0.15,6.8,0.68,"Core: Python standard library only · zero mandatory paid services","NumPy / SciPy / SymPy optional · no internal language model",fc="white",ec=GREY)
arrow(5,1.15,5,0.86)
fig.tight_layout(); fig.savefig(OUT+"fig1_architecture.png",dpi=300,bbox_inches="tight"); plt.close(fig)

# BCG data
rows=list(csv.DictReader(open("/home/hatch/workspace/sia-lab/evaluation/trackb/bcg_data.csv")))
for r in rows:
    r["yi"]=float(r["yi_log_or"]); r["vi"]=float(r["vi"]); r["se"]=math.sqrt(r["vi"]); r["ablat"]=float(r["ablat"])
# Fig2 forest
fig,ax=plt.subplots(figsize=(10,5.4))
ys=list(range(len(rows),0,-1))
for r,y in zip(rows,ys):
    lo,hi=r["yi"]-1.96*r["se"],r["yi"]+1.96*r["se"]
    ax.plot([lo,hi],[y,y],color=ACC,lw=1.4,solid_capstyle="round")
    ax.plot(r["yi"],y,"o",color=INK,ms=5)
ax.set_yticks(ys); ax.set_yticklabels([f'{r["author"]} {r["year"]} ({r["ablat"]:.0f}°)' for r in rows],fontsize=8)
ax.axvline(0,color=GREY,lw=1,ls="--")
# RE DL diamond -0.747392 CI [-1.124221,-0.370564]
ax.fill([-1.124221,-0.747392,-0.370564,-0.747392],[0.45,0.75,0.45,0.15],color=ACC2,alpha=0.9)
ax.text(-0.747392,-0.62,"RE (DL) log OR −0.747 [−1.124, −0.371]\nOR 0.474 [0.325, 0.690] · I² = 92.645%",ha="center",fontsize=8.5,color=ACC2,weight="bold")
ax.set_ylim(-1.25,len(rows)+0.8); ax.set_xlabel("Log odds ratio (BCG vs control; negative = protective) with 95% CI")
ax.set_title("BCG vaccine trials (Colditz et al. 1994; k = 13, N = 357,347)",weight="bold")
ax.grid(axis="x",alpha=0.25); [ax.spines[s].set_visible(False) for s in ["top","right","left"]]
fig.tight_layout(); fig.savefig(OUT+"fig2_bcg_forest.png",dpi=300,bbox_inches="tight"); plt.close(fig)

# Fig3 latitude (Phase III REML meta-regression, study 01 regenerated results)
fig,ax=plt.subplots(figsize=(8.6,4.8))
for r in rows:
    ax.errorbar(r["ablat"],r["yi"],yerr=1.96*r["se"],fmt="o",color=ACC,
                ecolor="#999999",elinewidth=0.9,capsize=2,ms=6)
xs=[10,58]; ax.plot(xs,[0.301045-0.031534*x for x in xs],color=INK,lw=1.8,label="Meta-regression (REML, all 13): slope \u22120.0315/degree")
ax.axhline(0,color=GREY,lw=1,ls="--"); ax.set_xlabel("Absolute latitude of study location (degrees)")
ax.set_ylabel("Log odds ratio (95% CI)")
ax.set_title("Efficacy increases with absolute latitude (p = 5.0\u00d710$^{-7}$, R\u00b2 analogue 85.1%)",weight="bold")
ax.legend(frameon=False,fontsize=8.5,loc="lower left"); ax.grid(alpha=0.25)
[ax.spines[s].set_visible(False) for s in ["top","right"]]
fig.tight_layout(); fig.savefig(OUT+"fig3_bcg_latitude.png",dpi=300,bbox_inches="tight"); plt.close(fig)

# Fig4 Phase III evaluation: behavioural ceiling + provenance
fig,axes=plt.subplots(1,2,figsize=(10,4.4),gridspec_kw={"width_ratios":[1,1.15]})
b=["A\nno Sia","B\nskills/prompts","C\ntools only","D\nfull Sia"]; m=[0.967,0.950,0.983,0.983]
axes[0].bar(b,m,color=[GREY,ACC,ACC2,INK],width=0.58)
axes[0].set_ylim(0,1.12); axes[0].set_ylabel("Mean rubric score (6 tasks, 1 repetition/cell)")
axes[0].set_title("(a) Multi-agent: ceiling effect, inconclusive",weight="bold",loc="left",fontsize=10)
for i,v in enumerate(m): axes[0].text(i,v+0.02,f"{v:.3f}",ha="center",fontsize=9,weight="bold")
axes[0].text(0.5,0.55,"19/24 answers at 1.000\nD\u2212A = +0.017, 95% CI [\u22120.026, +0.060]",ha="center",fontsize=8.5,color=INK,transform=axes[0].transAxes,bbox=dict(boxstyle="round,pad=0.35",fc="white",ec=GREY,alpha=0.92))
axes[0].grid(axis="y",alpha=0.25)
arms=["Sia","Plain files","Plain + hashes"]; comp=[10,5,9]; det=[8,6,8]; cause=[8,4,8]
x=range(len(arms)); w=0.26
axes[1].bar([i-w for i in x],comp,width=w,color=ACC,label="Audit completeness /10")
axes[1].bar(list(x),det,width=w,color=ACC2,label="Tamper detected /8")
axes[1].bar([i+w for i in x],cause,width=w,color=INK,label="Cause identified /8")
axes[1].set_xticks(list(x)); axes[1].set_xticklabels(arms,fontsize=8.5)
axes[1].set_ylim(0,11.5); axes[1].set_ylabel("Score")
axes[1].set_title("(b) Provenance: hashes are the active ingredient",weight="bold",loc="left",fontsize=10)
for vals,off in [(comp,-w),(det,0),(cause,w)]:
    for i,v in enumerate(vals): axes[1].text(i+off,v+0.25,str(v),ha="center",fontsize=8.5,weight="bold")
axes[1].legend(frameon=True,fontsize=7.5,loc="upper center",bbox_to_anchor=(0.5,-0.13),ncol=1); axes[1].grid(axis="y",alpha=0.25)
for ax in axes: [ax.spines[s].set_visible(False) for s in ["top","right"]]
fig.tight_layout(); fig.savefig(OUT+"fig4_evaluation.png",dpi=300,bbox_inches="tight"); plt.close(fig)
print("done")
