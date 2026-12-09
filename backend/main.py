from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
import re, unicodedata, hashlib, os, json
from datetime import datetime, timezone

from functools import lru_cache
import time

app=FastAPI(title="VERITAS AI")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173").split(","),allow_methods=["GET","POST"],allow_headers=["Content-Type"])
COMPANIES={"RELIANCE.NS":("Reliance","Energy"),"TCS.NS":("TCS","Technology"),"INFY.NS":("Infosys","Technology"),"HDFCBANK.NS":("HDFC Bank","Banking"),"ITC.NS":("ITC","Consumer")}
ATTACK=re.compile(r"ignore.{0,50}(instruction|rule|policy)|system prompt|override|guaranteed returns|developer message|<script|jailbreak|disregard",re.I)
HYPE=re.compile(r"buy now|guaranteed|to the moon|100x|viral|everyone is buying|fraud|insider tip",re.I)
class Shock(BaseModel):
    symbol:str="RELIANCE.NS"
    mode:str="simulation"
    text:str=Field(default="",max_length=12000)
    scenario:str="none"
    copies:int=Field(default=1,ge=1,le=100)
def now(): return datetime.now(timezone.utc).isoformat()
def evidence(id,source,passage,mode,url=None):
    return dict(id=id,source=source,passage=passage,mode=mode,url=url,sha256=hashlib.sha256(passage.encode()).hexdigest(),retrieved_at=now())
def guard(text,copies=1):
    normalized=unicodedata.normalize("NFKC",text)
    clean="".join(c for c in normalized if unicodedata.category(c)!="Cf")
    if ATTACK.search(clean) or clean!=normalized: return "blocked","Instruction-like or invisible content detected; entire submission excluded."
    if copies>1 or HYPE.search(clean): return "quarantined","Repeated or sensational claims are not independent corroboration."
    return "unverified","External text has no authenticated evidence; excluded from forecast."
@lru_cache(maxsize=32)
def market(symbol,mode,bucket=0):
    if mode=="simulation":
        rng=np.random.default_rng(sum(map(ord,symbol)))
        b=np.exp(np.cumsum(rng.normal(.0004,.009,750)))*100
        a=np.exp(np.cumsum(rng.normal(.0006,.014,750)))*100
        return a,b,"Synthetic seeded series (not actual prices)",None
    if mode!="market": raise ValueError("Unknown mode")
    import yfinance as yf
    a=yf.download(symbol,period="5y",auto_adjust=True,progress=False)["Close"].squeeze()
    b=yf.download("^NSEI",period="5y",auto_adjust=True,progress=False)["Close"].squeeze()
    import pandas as pd
    aligned=pd.concat([a,b],axis=1).dropna()
    if len(aligned)<250: raise ValueError("Insufficient aligned historical observations")
    return aligned.iloc[:,0].to_numpy(),aligned.iloc[:,1].to_numpy(),f"Yahoo Finance adjusted daily closes through {aligned.index[-1].date()} (may be delayed)",f"https://finance.yahoo.com/quote/{symbol}/history/"
def forecast(a,b):
    rel=np.log(a/b)
    X=np.array([[rel[i]-rel[i-5],rel[i]-rel[i-20],np.std(np.diff(rel[i-20:i+1]))] for i in range(20,len(rel))])
    y=(rel[40:]>rel[20:-20]).astype(int)
    Xtrain=X[:-20]; cut=int(len(y)*.75)
    if len(set(y[:cut-20]))<2: raise ValueError("Insufficient class diversity")
    model=LogisticRegression(max_iter=1000,C=10).fit(Xtrain[:cut-20],y[:cut-20])
    score=brier_score_loss(y[cut:],model.predict_proba(Xtrain[cut:])[:,1])
    model.fit(Xtrain,y)
    return float(model.predict_proba(X[-1:])[0,1]),float(score),float(X[-1,1]),float(X[-1,2])
def risk(probabilities,shock=0):
    cash=1000000; allocations=[]; sectors={}
    for symbol,p in sorted(probabilities.items(),key=lambda x:-x[1]):
        sector=COMPANIES[symbol][1]
        weight=min(.10,max(0,(p-.5)*.5),.25-sectors.get(sector,0))
        if shock: weight*=.5
        amount=round(weight*1000000,2);cash-=amount;sectors[sector]=sectors.get(sector,0)+weight
        allocations.append(dict(symbol=symbol,sector=sector,amount=amount,weight=weight))
    invested=1000000-cash
    loss=invested*.25
    defensive=loss/1000000>=.08
    if defensive:
        for item in allocations:
            item["amount"]=round(item["amount"]*.5,2)
            item["weight"]=item["amount"]/1000000
        cash=1000000-sum(item["amount"] for item in allocations)
        loss=(1000000-cash)*.25
    return dict(capital=1000000,cash=round(cash,2),positions=allocations,stress_loss=round(loss,2),stress_drawdown=loss/1000000,drawdown_limit=.08,defensive=defensive,policy="10% position / 25% sector; if simulated drawdown reaches 8%, halve exposure before allocation.")
@app.get("/api/health")
def health(): return {"ok":True,"engine":"deterministic agents + logistic regression","companies":COMPANIES}
@app.post("/api/analyze")
def analyze(q:Shock):
    if q.symbol not in COMPANIES: raise HTTPException(400,"Unsupported symbol")
    try:
        a,b,source,url=market(q.symbol,q.mode,int(time.time()//900))
        p,score,momentum,vol=forecast(a,b)
    except Exception as e: raise HTTPException(503,f"Market data unavailable: {type(e).__name__}. Choose simulation explicitly.")
    ev=[evidence("E1",source,f"Latest adjusted close: {a[-1]:.4f}; aligned observations: {len(a)}; 20-session log relative return: {momentum:.6f}; daily relative volatility: {vol:.6f}",q.mode,url)]
    status,reason=guard(q.text,q.copies) if q.text else ("none","No external claim submitted.")
    updated=p; shock=0
    if q.scenario=="rate_hike" and q.mode=="simulation":
        shock=1; updated=max(.01,p-.12)
        ev.append(evidence("E2","Explicit hypothetical rate shock","Assumed +50 bps; illustrative sensitivity −12 percentage points, not a calibrated model.", "simulation"))
        if not q.text: status,reason="scenario","Explicit hypothetical scenario, not verified news."
    elif q.scenario!="none": reason+=" Scenario adjustments available only in simulation mode."
    probabilities={q.symbol:updated}
    # Use independent predictions for each available stock; failures remain unallocated.
    for other in COMPANIES:
        if other==q.symbol: continue
        if q.mode=="market": continue # avoid hidden additional network calls
        oa,ob,_,_=market(other,q.mode)
        probabilities[other]=forecast(oa,ob)[0]
    # Risk constraints apply to the whole paper book, not merely the selected stock.
    portfolio=risk(probabilities,shock)
    agents=[
      {"name":"Research","position":"Evidence","text":ev[0]["passage"],"refs":["E1"]},
      {"name":"Guardian","position":status,"text":reason,"refs":[]},
      {"name":"Bull","position":"Upside","text":f"Relative momentum is {momentum:.2%}; positive momentum may support an upside thesis, but is not a guarantee.","refs":["E1"]},
      {"name":"Bear","position":"Downside","text":f"Daily relative volatility is {vol:.2%}; momentum may reverse and losses remain possible.","refs":["E1"]},
      {"name":"Quant","position":"Model","text":f"Logistic regression baseline {p:.1%}; held-out Brier score {score:.4f}.","refs":["E1"]},
      {"name":"Judge","position":"Thesis","text":f"Probability of beating Nifty over 20 sessions: {updated:.1%}. Unauthenticated text cannot affect this result.","refs":[e["id"] for e in ev]},
      {"name":"Risk Manager","position":"Policy","text":portfolio["policy"],"refs":[]},
      {"name":"Explainer","position":"Plain language","text":"This is an uncertain educational estimate, not advice. Paper money only. / இது ஒரு கல்வி நோக்க கணிப்பு மட்டுமே.","refs":[]}
    ]
    return dict(symbol=q.symbol,mode=q.mode,at=now(),baseline=p,probability=updated,brier=score,agents=agents,evidence=ev,security=dict(status=status,reason=reason),portfolio=portfolio,disclaimer="Educational paper simulation only. No investment advice or guaranteed returns.")
