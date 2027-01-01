"""Generate original bilingual documentation graphics from aggregate test evidence.

Requires Pillow; no access to Home Assistant, network, journals or private input.
Counts derive from the 2027-01-01 post-restart observation in docs/test-results.md.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

MEDIA = Path(__file__).resolve().parents[1] / "docs" / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
BG = "#101E2E"
CARD = "#1A2B3C"
BORDER = "#31485A"
TEXT = "#F2F7FC"
MUTED = "#B7C7D6"
GREEN = "#3BE4B0"
BLUE = "#6BB9FF"
AMBER = "#FFD38F"
SCALE = 2

def make(w, h):
    im = Image.new("RGB", (w*SCALE, h*SCALE), BG)
    return im, ImageDraw.Draw(im)

def font(size, bold=False):
    return ImageFont.truetype(str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size*SCALE)

def box(draw, bounds, radius=18, fill=CARD, stroke=BORDER):
    draw.rounded_rectangle(tuple(x*SCALE for x in bounds), radius*SCALE, fill=fill, outline=stroke, width=SCALE)

def tx(draw, x, y, msg, size, color=TEXT, bold=False, anchor="lt"):
    f=font(size,bold)
    draw.text((x*SCALE,y*SCALE),msg,font=f,fill=color,anchor=anchor)
    return draw.textbbox((x*SCALE,y*SCALE),msg,font=f,anchor=anchor)

def l(draw, points, fill=MUTED, width=2):
    draw.line([(a*SCALE,b*SCALE) for a,b in points],fill=fill,width=width*SCALE,joint="curve")

def arrow(draw,x1,y,x2):
    l(draw,[(x1,y),(x2,y)],GREEN,3)
    l(draw,[(x2-9,y-7),(x2,y),(x2-9,y+7)],GREEN,3)

def save(im, name):
    im.resize((im.width//SCALE, im.height//SCALE),Image.Resampling.LANCZOS).save(MEDIA/name, optimize=True)

def setup(lang):
    de=lang=="de"
    im,d=make(1320,530)
    tx(d,44,32,"LocalThings Energy",33,bold=True)
    tx(d,44,82,"So funktioniert die Einrichtung" if de else "How setup works",22)
    tx(d,1276,40,"ALPHA 9.1",16,GREEN,True,anchor="rt")
    items=(
      [("LocalThings","Gerät zuerst einrichten",["TV in Home Assistant","bereits autorisiert.",""],BLUE),
       ("Energy-Assistent","Geeignete TVs erkennen",["Vorhandene Geräte prüfen,","Quelle auswählen und","Lesezugriff bestätigen."],GREEN),
       ("Energiesensoren","Messwerte erhalten",["Wh, berechnete W,","Datenqualität und","Diagnose anzeigen."],GREEN)]
      if de else
      [("LocalThings","Set up the TV first",["TV already authorized","in Home Assistant.",""],BLUE),
       ("Energy wizard","Discover eligible TVs",["Check existing devices,","select a source and","confirm read access."],GREEN),
       ("Energy sensors","Receive readings",["Reported Wh, calculated W,","data quality and","diagnostic counters."],GREEN)])
    for i,(name,subtitle,body,col) in enumerate(items):
        x=44+i*424
        box(d,(x,130,x+384,406),22)
        box(d,(x+22,152,x+72,200),10,fill="#263E50",stroke="#38586B")
        tx(d,x+47,176,str(i+1),22,col,True,anchor="mm")
        tx(d,x+22,221,name,26,bold=True)
        tx(d,x+22,258,subtitle,18,col,True)
        for j,s in enumerate(body):tx(d,x+22,299+j*28,s,18,MUTED)
        if i<2: arrow(d,x+390,267,x+416)
    box(d,(44,432,1276,499),15,fill="#142C35",stroke="#275B56")
    tx(d,66,451,"Keine zweite Gerätekopplung. Der bestehende LocalThings-Zugang wird genutzt." if de else "No second pairing. The existing authorized LocalThings connection is reused.",20,GREEN)
    save(im,f"setup-{lang}.png")

def evidence(lang):
    de=lang=="de"
    im,d=make(1320,890)
    tx(d,44,32,"Stabilität im Live-Test" if de else "Live stability evidence",34,bold=True)
    tx(d,44,80,"Alpha 9.1  ·  HA 2026.12.4  ·  LocalThings 0.45.0  ·  Push",20,MUTED)
    tx(d,1276,38,"01.01.2027" if de else "2027-01-01",16,GREEN,True,anchor="rt")
    # Summary above chart: all aggregate technical metrics, no private usage.
    sums=[("2 h 9 min","Testdauer" if de else "Observation"),("17","Neue gültige Meldungen" if de else "New accepted reports"),("94/94","Isolierte Tests" if de else "Isolated tests")]
    for i,(n,desc) in enumerate(sums):
        x=44+i*416
        box(d,(x,122,x+400,230))
        tx(d,x+20,139,n,36,GREEN,True)
        tx(d,x+20,187,desc,18,MUTED)
    # Chart 1: sample counts with zero origin, axes are explicit.
    box(d,(44,250,648,607))
    tx(d,66,270,"Akzeptierte Meldungen" if de else "Accepted reports",23,bold=True)
    tx(d,66,302,"Je Fernseher" if de else "Per television",16,MUTED)
    x0=165; span=419
    for i,tick in enumerate([0,2,4,6,8,10]):
        xx=x0+span*tick/10
        l(d,[(xx,341),(xx,516)],BORDER,1)
        tx(d,xx,536,str(tick),16,MUTED,anchor="mt")
    for j,(tv,n,col) in enumerate([("TV A",8,BLUE),("TV B",9,GREEN)]):
        y=365+j*78
        tx(d,66,y+15,tv,18,bold=True)
        d.rounded_rectangle((x0*SCALE,y*SCALE,(x0+span*n/10)*SCALE,(y+35)*SCALE),8*SCALE,fill=col)
        tx(d,x0+span*n/10+12,y+17,str(n),20,col,True,anchor="lm")
    tx(d,66,577,"Anzahl gültiger Meldungen" if de else "Number of accepted reports",16,MUTED)
    # Chart 2: aggregate measurement interval histogram, real 15 successive gaps.
    box(d,(664,250,1276,607))
    tx(d,686,270,"Beobachtete Messabstände" if de else "Observed sample spacing",23,bold=True)
    tx(d,686,302,"15 Abstände, beide TVs kombiniert" if de else "15 gaps, both TVs combined",16,MUTED)
    base=516; top=345
    for tick in (0,5,10):
        yy=base-(base-top)*tick/10
        l(d,[(741,yy),(1246,yy)],BORDER,1)
        tx(d,728,yy,str(tick),16,MUTED,anchor="rm")
    for j,(secs,n,col) in enumerate([(910,10,BLUE),(911,5,GREEN)]):
        x=845+j*228; h=(base-top)*n/10
        d.rounded_rectangle(((x-63)*SCALE,(base-h)*SCALE,(x+63)*SCALE,base*SCALE),8*SCALE,fill=col)
        tx(d,x,base-h-12,str(n),21,col,True,anchor="mb")
        tx(d,x,536,f"{secs} s",18,TEXT,True,anchor="mt")
    tx(d,686,577,"Häufigkeit je Messabstand" if de else "Frequency by measured gap",16,MUTED)
    # Error counters and honest limitation.
    box(d,(44,625,1276,753))
    tx(d,66,645,"Diagnose im Testzeitraum" if de else "Diagnostics during observation",22,bold=True)
    labs=["Doppelt","Verworfen","Verloren","Neu verbunden","Anmeldefehler"] if de else ["Duplicates","Rejected","Dropped","Reconnects","Subscribe failures"]
    for i,label in enumerate(labs):
        x=66+i*246
        tx(d,x,683,"0",26,GREEN,True)
        tx(d,x,717,label,15,MUTED)
    box(d,(44,770,1276,850),15,fill="#302B29",stroke="#65513A")
    tx(d,66,787,"Grenze des Tests" if de else "Test limitation",18,AMBER,True)
    tx(d,66,815,"Keine nativen Wattwerte beobachtet; unabhängige Messgenauigkeit und echte Wiederverbindung offen." if de else "No native watts observed; physical measurement accuracy and real reconnect remain unverified.",17,TEXT)
    save(im,f"evidence-{lang}.png")

if __name__=="__main__":
    for lang in ("de","en"):
        setup(lang)
        evidence(lang)
