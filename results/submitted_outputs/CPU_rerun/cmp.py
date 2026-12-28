import pandas as pd, numpy as np, sys, pathlib
a=pathlib.Path('/home/claude/run/orig_metrics'); b=pathlib.Path('results/metrics')
for n in sys.argv[1:]:
    for f in sorted(b.glob(n)):
        o=a/f.name
        if not o.exists(): print(f.name,'no shipped copy'); continue
        x,y=pd.read_csv(o),pd.read_csv(f)
        if x.shape!=y.shape or list(x.columns)!=list(y.columns): print(f.name,'SHAPE differs',x.shape,y.shape); continue
        num=x.select_dtypes('number').columns
        d=np.abs(x[num].to_numpy(float)-y[num].to_numpy(float)); nanm=(x[num].isna()!=y[num].isna()).to_numpy().sum()
        skip=[c for c in num if any(k in c.lower() for k in('second','time','runtime','_ms'))]
        keep=[i for i,c in enumerate(num) if c not in skip]; d=d[:,keep]
        txt=(x.drop(columns=num).fillna('').astype(str)!=y.drop(columns=num).fillna('').astype(str)).to_numpy().sum()
        print(f.name,x.shape,'max abs diff %.3g'%np.nanmax(d),'cells>1e-6:',int((d>1e-6).sum()),'nan mismatch',nanm,'text mismatch',txt, 'skipped',skip)
