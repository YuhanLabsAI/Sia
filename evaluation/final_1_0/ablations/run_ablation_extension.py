#!/usr/bin/env python3
"""Preregistered extension: A1 causal ablation, 20 seeds (1000-1019;
first 10 identical to original). Reuses causal_arm unchanged."""
import json, os, sys
ROOT=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..",".."))
sys.path.insert(0, os.path.join(ROOT,"src"))
sys.path.insert(0, os.path.join(ROOT,"studies","phase3"))
sys.path.insert(0, os.path.join(ROOT,"studies","phase3","skills_evaluation"))
from common import StudyContext
from run_ablations import causal_arm
import statistics
ctx=StudyContext("final-ablation-extension")
reps=[causal_arm(ctx,1000+i) for i in range(20)]
out={"seeds":[1000+i for i in range(20)],"true_ate":1.76,"replicates":reps,"means":{}}
for k in reps[0]:
    vals=[r[k] for r in reps]
    out["means"][k]={"mean":statistics.mean(vals),"sd":statistics.pstdev(vals),
                     "mean_first10":statistics.mean(vals[:10]),"mean_last10":statistics.mean(vals[10:])}
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"ablation_extension_20seeds.json"),"w"),indent=1)
print(json.dumps(out["means"],indent=1))
