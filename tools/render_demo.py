"""Generate original README demo cards and a bilingual animated setup guide.

All values are synthetic examples, not real device or household data.
Requires Pillow and DejaVu Sans fonts (same as render_readme_graphics.py).
No Home Assistant connection, browser capture, or private input.
"""
from pathlib import Path
from PIL import Image, ImageDraw
from render_readme_graphics import (
    make, box, tx, l, save, MEDIA, SCALE, BG, CARD, BORDER,
    TEXT, MUTED, GREEN, BLUE, AMBER
)

def dashboard(lang):
    de = lang == "de"
    im, d = make(1320, 760)
    tx(d,44,32,"LocalThings Energy",35,bold=True)
    tx(d,44,81,"Beispiel-Dashboard" if de else "Example dashboard",21,MUTED)
    box(d,(949,33,1276,81),12,fill="#302B29",stroke="#65513A")
    tx(d,1112,57,"SYNTHETISCHE DEMODATEN" if de else "SYNTHETIC DEMO DATA",17,AMBER,True,anchor="mm")
    # Two hypothetical examples. Deliberately different from any actual TV data.
    configs = [("TV A","18,20" if de else "18.20","72","0,224" if de else "0.224",GREEN),
               ("TV B","1,01" if de else "1.01","4","0,018" if de else "0.018",BLUE)]
    for i,(name,wh,w,kwh,col) in enumerate(configs):
        x=44+i*626
        box(d,(x,130,x+606,632),22)
        tx(d,x+26,152,name,25,bold=True)
        tx(d,x+580,160,"Push aktiv" if de else "Push active",17,GREEN,True,anchor="rt")
        tx(d,x+26,198,w+" W",64,col,True)
        tx(d,x+26,276,"Vorläufiger Mittelwert" if de else "Provisional average",19,AMBER)
        l(d,[(x+26,321),(x+580,321)],BORDER,1)
        fields=[
            ("Gemeldete Energie" if de else "Reported energy",wh+" Wh"),
            ("Native Leistung" if de else "Native power","—"),
            ("Heute (vorläufig)" if de else "Today (provisional)",kwh+" kWh"),
            ("Messintervall" if de else "Sample spacing","910 s"),
            ("Datenqualität" if de else "Data quality","Ungeprüft" if de else "Unverified"),
        ]
        for j,(label,val) in enumerate(fields):
            yy=342+j*50
            tx(d,x+27,yy,label,19,MUTED)
            tx(d,x+578,yy,val,20,TEXT,True,anchor="rt")
            if j<len(fields)-1: l(d,[(x+27,yy+35),(x+579,yy+35)],BORDER,1)
    box(d,(44,656,1276,719),13,fill="#302B29",stroke="#65513A")
    tx(d,66,672,"Nur ein Beispiel: Werte sind frei erfunden. Kein Screenshot, keine Live-Messung, keine Abrechnung." if de else
       "Illustration only: all readings are synthetic. Not a screenshot, live measurement, or billing data.",18,AMBER)
    save(im,f"dashboard-demo-{lang}.png")

def walkthrough(lang):
    de=lang=="de"
    titles=["LocalThings vorhanden","Energy hinzufügen","Fernseher auswählen","Messdaten empfangen"] if de else [
        "LocalThings ready","Add Energy","Choose a TV","Receive readings"]
    lines=[
        ["Fernseher bereits in LocalThings eingerichtet.","Keine erneute Kopplung oder Schlüsselübergabe."],
        ["Einstellungen → Geräte & Dienste","Integration hinzufügen → LocalThings Energy"],
        ["Geeignete Geräte aus LocalThings werden erkannt.","Empfohlene Quelle übernehmen; bei Push Lesezugriff bestätigen."],
        ["Wh und Diagnosedaten werden empfangen.","Experimentelle Wattberechnung optional; keine geeichten Werte."]
    ] if de else [
        ["The television is already configured in LocalThings.","No new pairing or transfer of credentials."],
        ["Settings → Devices & services","Add integration → LocalThings Energy"],
        ["Eligible devices in LocalThings are discovered.","Keep the suggested source; confirm read access for Push."],
        ["Reported Wh and diagnostic counters arrive.","Calculated watts are optional and not calibrated."]
    ]
    frames=[]
    for active in range(4):
        im,d=make(1320,590)
        tx(d,44,32,"LocalThings Energy",33,bold=True)
        tx(d,44,82,"Einrichtungsassistent · animierte Illustration" if de else "Setup wizard · animated illustration",21,MUTED)
        tx(d,1276,40,"ALPHA 9.1",16,GREEN,True,anchor="rt")
        for i,title in enumerate(titles):
            x=44+i*312
            selected=i==active
            box(d,(x,132,x+296,270),17,fill="#183B40" if selected else CARD,stroke=GREEN if selected else BORDER)
            tx(d,x+20,150,str(i+1),26,GREEN if selected else MUTED,True)
            tx(d,x+20,202,title,19,TEXT,True)
        box(d,(44,299,1276,491),19,fill="#18303E",stroke="#335969")
        tx(d,68,321,titles[active],33,bold=True)
        for i,line in enumerate(lines[active]):
            tx(d,68,384+i*38,line,22,MUTED)
        tx(d,44,532,"Schematische Anleitung, keine Aufnahme einer echten Einrichtung." if de else
           "Illustrative walkthrough, not a recording of an actual setup.",18,AMBER)
        frame=im.resize((1320,590),Image.Resampling.LANCZOS).convert("P",palette=Image.Palette.ADAPTIVE,colors=128)
        frames.append(frame)
    frames[0].save(MEDIA/f"setup-walkthrough-{lang}.gif",save_all=True,append_images=frames[1:],
        loop=0,duration=[2500,3000,3500,3500],disposal=2,optimize=True)

if __name__=="__main__":
    for lang in ("de","en"):
        dashboard(lang)
        walkthrough(lang)
