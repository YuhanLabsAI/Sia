"""Plain OLS analysis. Run: python3 analyze.py"""
import csv, json
rows=list(csv.DictReader(open('data.csv')))
xs=[float(r['x']) for r in rows]
ys=[float(r['y']) for r in rows]
n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
print(json.dumps({'slope': slope, 'intercept': my-slope*mx, 'n': n}))
