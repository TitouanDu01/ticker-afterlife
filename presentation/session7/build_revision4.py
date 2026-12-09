"""Create synchronized, editable revision-four slides and a timed speech.

The JSON layout is also used to update the existing saved native deck.
No research model or canonical dataset is changed.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import shutil
from datetime import datetime, timezone

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "presentation"
SESSION = BASE / "session7"
W, H = 1280, 720
C = {"dark": "142F27", "cream": "F2F0E7", "lime": "C5EB5B", "muted": "BCCDC3",
     "sage": "507767", "card": "24473A", "line": "3E6051", "amber": "F4BF83", "pale": "E3E9DF"}


def words(s):
    return re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", s)


def text(value, x, y, w, h, size=28, color="cream", bold=False, font="Arial", name=""):
    return {"kind": "text", "name": name or re.sub(r"\W+", "-", value[:30]).strip("-"),
            "text": value, "x": x, "y": y, "w": w, "h": h, "size": size,
            "color": C.get(color, color), "bold": bold, "font": font}


def rect(x, y, w, h, color, name="panel"):
    return {"kind": "rect", "name": name, "x": x, "y": y, "w": w, "h": h, "fill": C.get(color, color)}


def assemble():
    draft = (SESSION / "revision4_story_draft.md").read_text(encoding="utf-8")
    sections = re.findall(r"## Slide \d [—–-] [^\n]+\n(.*?)(?=\n## |\Z)", draft, re.S)
    assert len(sections) == 3, "Expected exactly three speech sections"
    speeches = [re.sub(r"(?<!\n)\n(?!\n)", " ", s.strip()) for s in sections]
    speeches[0] = speeches[0].replace("Ticker Afterlife starts with this identity problem, before we choose the learning algorithm.",
                                     "Ticker Afterlife checks identity before modelling.")
    speeches[1] = speeches[1].replace("That makes the result checkable, even when the answer is uncertain.\n\n", "")
    speeches[2] = speeches[2].replace("The final question is simple: are we following the right company?",
                                     "Before any backtest: are we following the right company?")
    assert len(speeches) == 3
    common_notes = (
        "Current facts: docs/STATUS.md and docs/DATA_QUALITY.md (16 November2026 audit). "
        "23,372 is stored historical issuer IDs within current derived NYSE/Nasdaq stock/ADR scope, "
        "not unique independent businesses, complete market coverage or PERMNO-equivalent security identities. "
        "A CIK identifies a registrant; securities and legal successors remain separate. "
        "Source snapshots/filing dates do not establish a continuous tradable lifetime. "
        "Local Python/CSV/Parquet artifacts work; a public permitted-source release is planned. "
        "No measured improvement in investment returns. Code checks do not establish historical truth."
    )
    notes = [
        "S examples are verified lookup snapshots, not exact handoff dates: S/2010-06-01 gives Sprint Corporation CIK101830; "
        "S/2024-06-03 gives SentinelOne Inc CIK1583708. FB changed to META on9June2022, distinct from the October2021 corporate rename. "
        "Primary notices: https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx ; "
        "https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2022-125 . "
        "Identity corruption and survivorship bias are distinct: current-only universe selection causes survivorship bias; a symbol-only join can mix issuers. "
        "Do not claim that all vendors mishandle renames or that Yahoo/Stooq have only current companies.",
        common_notes + " Sources and API: docs/METHOD.md, docs/STATUS.md, src/ticker_afterlife/api.py. "
        "Sources can be stale, dependent or incomplete. Agreement is support, not certainty. "
        "Do not restore the old provider YES/NO comparison or promises of full free US history. "
        "Free instrument mapping and historical security masters already exist; see docs/SOURCE_REVIEW.md.",
        "Measured study: docs/TICKER_REASSIGNMENT_ML_PILOT.md and data/experiments/reassignment_pilot_v1. "
        "Fixed competing-risk logistic hazard; earlier/later ticker-CIK component-separated cohorts. "
        "First return in8quarterly observations carries a different native vendor CIK. An absence is not proven delisting or symbol availability. "
        "Test1887episodes:1883resolved with49events,4unresolved. The top189priorityepisodes contain7events and182non-events;42events missed. "
        "Precision7/189=3.7%; recall7/49=14.3%; ROC-AUC0.5198. Source-derived retrospective target, not proven unrelated-company ticker reuse, "
        "bankruptcy or a calibrated exact-date forecast. Same-CIK first return is a competing outcome. Source maintenance limits point-in-time interpretation. "
        "No ML model was refitted for these slides. Separate graph/name pilot also failed:57weak reference matches; "
        "rule19TP/629FP, logistic21TP/1984FP; joint graph criterion failed. Different task/cohort; do not compare these as scores on the return test. "
        "A future corporate-action reader is proposed only (docs/OTHER_ML_IDEAS_20261116.md). "
        "AI assistance: research, code, documentation and slide design; Simon remains responsible for checking and explaining the work."
    ]
    slides = []
    e = [text("TICKER AFTERLIFE",64,34,760,32,22,"lime",True),
         text("01  /  THE IDENTITY PROBLEM",898,38,318,24,15,"muted"),
         text("Same ticker.\nDifferent company.",60,96,1158,154,64,"cream",True),
         rect(64,292,550,200,"card","sprint-card"),rect(642,292,574,200,"card","sentinelone-card"),
         text("2010  /  LOOKUP",89,312,480,28,19,"lime",True),
         text("S",84,351,112,106,86,"cream",True),text("Sprint",222,372,350,56,38,"cream",True),
         text("2024  /  LOOKUP",668,312,500,28,19,"lime",True),
         text("S",664,351,112,106,86,"cream",True),text("SentinelOne",802,372,382,56,38,"cream",True),
         text("One issuer can also change ticker",64,530,940,37,25,"muted"),
         text("FB  →  META",62,575,570,56,44,"lime",True),
         text("9 June 2022",685,589,510,31,23,"cream"),
         text("Check the issuer before joining stock data.",64,648,1120,38,28,"cream",True),
         text("Simon  ·  Machine Learning for Finance  |  S snapshots: 1 Jun 2010 / 3 Jun 2024",64,694,1150,18,13,"muted")]
    slides.append({"title":"Same ticker. Different company.","background":C["dark"],"elements":e})
    e = [text("TICKER AFTERLIFE",64,34,720,32,22,"sage",True),
         text("02  /  THE WORKING PROJECT",914,38,310,24,15,"sage"),
         text("A ticker. A date.\nThe evidence.",60,96,1140,145,60,"dark",True),
         text("23,372",58,285,530,108,88,"dark",True),
         text("stored historical issuer IDs",64,407,535,43,30,"dark",True),
         text("NYSE + Nasdaq scope\nIncluding delisted issuers",64,464,520,77,25,"sage"),
         rect(650,278,566,267,"pale","lookup-card"),
         text("TICKER + DATE",674,299,510,27,18,"sage",True),
         text("S  ·  2010-06-01",674,345,510,42,31,"dark",True),
         text("Sprint Corporation",674,407,510,49,33,"dark",True),
         text("CIK 101830",674,468,510,33,24,"sage"),
         text("Source links + uncertainty flags",674,511,510,29,22,"sage"),
         rect(64,577,1152,2,"sage","pipeline-rule"),
         text("COLLECT",64,596,340,25,17,"sage",True),text("Filings + notices + archives",64,632,352,33,22,"dark"),
         text("RECONCILE",458,596,340,25,17,"sage",True),text("Keep dated claims + conflicts",458,632,354,33,22,"dark"),
         text("SERVE",857,596,340,25,17,"sage",True),text("Python package + exports",857,632,354,33,22,"dark"),
         text("16 Nov 2026 audit snapshot  ·  Coverage incomplete  ·  Public release planned",64,694,1145,18,13,"sage")]
    slides.append({"title":"A ticker. A date. The evidence.","background":C["cream"],"elements":e})
    e = [text("TICKER AFTERLIFE",64,34,720,32,22,"lime",True),
         text("03  /  THE MEASURED ML TEST",904,38,320,24,15,"muted"),
         text("Can a ticker’s next life\nbe predicted?",60,96,1160,139,58,"cream",True),
         text("Logistic hazard model  ·  First return with a different issuer ID",64,252,1150,38,25,"muted"),
         text("7 / 49",58,326,500,105,88,"lime",True),
         text("target events found",64,446,500,42,29,"cream",True),
         text("42 missed",64,502,490,35,25,"muted"),
         text("189 priority cases",664,331,548,43,32,"cream",True),
         text("7 events",665,393,546,34,24,"lime",True),
         rect(666,438,19.26,32,"lime","found-events-7-of-189"),
         rect(685.26,438,500.74,32,"line","non-events-182-of-189"),
         text("182 non-events flagged",665,491,548,39,27,"amber",True),
         rect(64,568,1152,67,"lime","decision-band"),
         text("Prediction remains weak.",85,584,760,39,30,"dark",True),
         text("Not deployed",929,588,260,31,24,"dark",True),
         text("Before any backtest: check the company.",64,655,1150,38,31,"cream",True),
         text("Source-derived identifier changes, not proven unrelated-company reuse  ·  AI-assisted; checked by Simon",64,699,1150,17,12.5,"muted")]
    slides.append({"title":"Can a ticker’s next life be predicted?","background":C["dark"],"elements":e})
    for i,s in enumerate(slides):
        s.update(speech=speeches[i],notes=notes[i],cue_words=["S / FB TO META / SAME COMPANY?",
                 "TICKER + DATE / EVIDENCE / INCOMPLETE / LOCAL PACKAGE",
                 "FIRST RETURN / 7 OF 49 / 189 PRIORITIES / 182 NON-EVENTS / WEAK"][i])
    total = sum(len(words(s)) for s in speeches)
    return {"revision":4,"date":"2026-11-17","canvas":{"width":W,"height":H},"slides":slides,
            "spoken_words":[len(words(s)) for s in speeches],"total_spoken_words":total,
            "timing":{"pause_seconds":20,"at_90_wpm_seconds":total/90*60+20,
                      "at_95_wpm_seconds":total/95*60+20,"at_100_wpm_seconds":total/100*60+20},
            "timing_scope":"Estimate from written-out spoken numbers; rehearse once. Optional Q&A not included.",
            "public_deck_page_id":"page_6461a7b826a88191b8abbe878bf3e9cc"}


def main():
    data = assemble()
    for name,font in [("Arial","arial.ttf"),("Arial-Bold","arialbd.ttf")]:
        pdfmetrics.registerFont(TTFont(name,str(Path('C:/Windows/Fonts')/font)))
    # Preserve every superseded user-facing file once before replacing it.
    old = SESSION / "superseded_before_revision4"
    old.mkdir(exist_ok=True)
    for name in ["Ticker_Afterlife_slides.pdf","Ticker_Afterlife_speech.pdf","ticker_afterlife_talk.html"]:
        if (BASE/name).exists() and not (old/name).exists():shutil.copy2(BASE/name,old/name)
    (SESSION/"revision4_narrative.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    deck = Presentation();deck.slide_width=Inches(W/96);deck.slide_height=Inches(H/96)
    pdf = canvas.Canvas(str(BASE/"Ticker_Afterlife_slides.pdf"),pagesize=(W,H))
    pdf.setTitle("Ticker Afterlife — revised three-slide presentation")
    html_slides=[]
    qa=[]
    for index,s in enumerate(data['slides']):
        slide=deck.slides.add_slide(deck.slide_layouts[6]);slide.background.fill.solid();slide.background.fill.fore_color.rgb=RGBColor.from_string(s['background'])
        slide.notes_slide.notes_text_frame.text = f"EXACT CORE SPEECH\n\n{s['speech']}\n\nCUES\n{s['cue_words']}\n\nSOURCES / OPTIONAL Q&A\n{s['notes']}"
        pdf.setFillColor(HexColor('#'+s['background']));pdf.rect(0,0,W,H,fill=1,stroke=0)
        fragments=[]
        for e in s['elements']:
            assert e['x']>=0 and e['y']>=0 and e['x']+e['w']<=W and e['y']+e['h']<=H, e
            if e['kind']=='rect':
                shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*[Inches(e[k]/96) for k in ['x','y','w','h']]);shape.name=e['name']
                shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(e['fill']);shape.line.fill.background()
                pdf.setFillColor(HexColor('#'+e['fill']));pdf.rect(e['x'],H-e['y']-e['h'],e['w'],e['h'],fill=1,stroke=0)
                fragments.append(f'<div class="shape" style="left:{e["x"]}px;top:{e["y"]}px;width:{e["w"]}px;height:{e["h"]}px;background:#{e["fill"]}"></div>')
            else:
                tf=slide.shapes.add_textbox(*[Inches(e[k]/96) for k in ['x','y','w','h']]).text_frame
                tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0;tf.word_wrap=False
                font='Arial-Bold' if e['bold'] else 'Arial'
                for n,line in enumerate(e['text'].split('\n')):
                    p=tf.paragraphs[0] if n==0 else tf.add_paragraph();p.text=line;p.font.name=e['font'];p.font.size=Pt(e['size']*.75);p.font.bold=e['bold'];p.font.color.rgb=RGBColor.from_string(e['color']);p.space_before=Pt(0);p.space_after=Pt(0);p.line_spacing=1.08
                    width=pdfmetrics.stringWidth(line,font,e['size'])
                    if width>e['w']+1:qa.append({'slide':index+1,'text':line,'reason':'horizontal overflow','actual':width,'allowed':e['w']})
                    pdf.setFillColor(HexColor('#'+e['color']));pdf.setFont(font,e['size']);pdf.drawString(e['x'],H-e['y']-e['size']*.91-n*e['size']*1.08,line)
                needed=e['size']*.91+(len(e['text'].split('\n'))-1)*e['size']*1.08
                if needed>e['h']+1:qa.append({'slide':index+1,'text':e['text'],'reason':'vertical overflow','actual':needed,'allowed':e['h']})
                fragments.append(f'<div class="shape text" style="left:{e["x"]}px;top:{e["y"]}px;width:{e["w"]}px;height:{e["h"]}px;font-size:{e["size"]}px;color:#{e["color"]};font-weight:{700 if e["bold"] else 400}">{html.escape(e["text"]).replace(chr(10),"<br>")}</div>')
        html_slides.append(f'<section class="slide" data-index="{index}" aria-label="{html.escape(s["title"])}" style="background:#{s["background"]}">'+''.join(fragments)+'</section>')
        pdf.showPage()
    if qa:raise RuntimeError('Slide text does not fit: '+json.dumps(qa,ensure_ascii=False))
    pdf.save();deck.save(BASE/"Ticker_Afterlife_slides.pptx")
    speech=["TICKER AFTERLIFE — REVISED ENGLISH SPEECH",f"{data['total_spoken_words']} spoken words. About 3:30–3:50 with pauses; rehearse once.","Target: finish before 4:00. Optional questions are outside this script.",""]
    for i,s in enumerate(data['slides']):speech += [f"SLIDE {i+1} — {s['title']}","Cues: "+s['cue_words'],"",s['speech'],""]
    (SESSION/"Speech_EN_under4min_v4.txt").write_text('\n'.join(speech),encoding='utf-8')
    styles={"title":ParagraphStyle('title',fontName='Arial-Bold',fontSize=21,leading=25,spaceAfter=8),
            "small":ParagraphStyle('small',fontName='Arial',fontSize=9,leading=12,spaceAfter=9,textColor=HexColor('#507767')),
            "head":ParagraphStyle('head',fontName='Arial-Bold',fontSize=12,leading=15,spaceBefore=10,spaceAfter=5),
            "body":ParagraphStyle('body',fontName='Arial',fontSize=11.7,leading=15.5,spaceAfter=6)}
    story=[Paragraph('Ticker Afterlife',styles['title']),Paragraph(f"Exact English speech · {data['total_spoken_words']} spoken words · aim for 3:30–3:50 with pauses.<br/>Rehearse once; the optional source and Q&amp;A notes are in the editable slides.",styles['small'])]
    for i,s in enumerate(data['slides']):
        story.append(Paragraph(f"{i+1}. {html.escape(s['title'])}",styles['head']))
        for para in s['speech'].split('\n\n'):story.append(Paragraph(html.escape(para),styles['body']))
    SimpleDocTemplate(str(BASE/"Ticker_Afterlife_speech.pdf"),pagesize=A4,leftMargin=47,rightMargin=47,topMargin=37,bottomMargin=35).build(story)
    js='''let active=0;const slides=[...document.querySelectorAll('.slide')];function fit(){const k=Math.min(innerWidth/1280,(innerHeight-54)/720);document.getElementById('stage').style.transform=`scale(${k})`;}function show(n){active=Math.max(0,Math.min(2,n));slides.forEach((s,i)=>s.hidden=i!==active);document.getElementById('counter').textContent=`${active+1} / 3`;document.getElementById('notes').textContent=content[active].speech;}addEventListener('resize',fit);addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(active+1);}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(active-1);}if(e.key.toLowerCase()==='n')document.getElementById('notes').hidden=!document.getElementById('notes').hidden;});document.getElementById('prev').onclick=()=>show(active-1);document.getElementById('next').onclick=()=>show(active+1);document.getElementById('toggle').onclick=()=>document.getElementById('notes').hidden=!document.getElementById('notes').hidden;fit();show(0);'''
    document='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ticker Afterlife · revised presentation</title><style>*{box-sizing:border-box}body{margin:0;background:#101b16;font-family:Arial,sans-serif;overflow:hidden}#viewport{display:flex;align-items:center;justify-content:center;height:calc(100vh - 54px)}#stage{width:1280px;height:720px;flex:none;position:relative;transform-origin:center center}.slide{width:1280px;height:720px;position:absolute;inset:0}.shape{position:absolute}.text{line-height:1.08;white-space:nowrap}nav{height:54px;display:flex;gap:20px;align-items:center;justify-content:center;color:#f2f0e7}button{background:#24473a;color:#f2f0e7;border:1px solid #507767;padding:7px 16px;cursor:pointer;border-radius:4px}#notes{position:fixed;z-index:3;bottom:60px;left:8%;right:8%;max-height:42vh;overflow:auto;background:#fff9eb;color:#142f27;padding:22px;border-radius:8px;white-space:pre-wrap;line-height:1.5;font-size:18px}@media print{body{overflow:visible;background:white}nav,#notes{display:none}#viewport{height:auto;display:block}#stage{transform:none!important;height:auto}.slide{display:block!important;position:relative;break-after:page}.slide[hidden]{display:block}}</style><div id="viewport"><main id="stage">'+''.join(html_slides)+'</main></div><nav><button id="prev">← Previous</button><span id="counter">1 / 3</span><button id="next">Next →</button><button id="toggle">Speech / N</button></nav><aside id="notes" hidden></aside><script>const content='+json.dumps(data['slides'],ensure_ascii=False).replace('</', '<' + chr(92) + '/')+';'+js+'</script></html>'
    (BASE/"ticker_afterlife_talk.html").write_text(document,encoding='utf-8')
    manifest={"revision":4,"created_at_utc":datetime.now(timezone.utc).isoformat(),"page_id":data['public_deck_page_id'],"slides":3,
              "speech_words":data['spoken_words'],"total_speech_words":data['total_spoken_words'],"timing":data['timing'],"bounds_and_text_width_check":"PASS",
              "originals_preserved":str(old.relative_to(ROOT)),"native_deck_update":"pending","rendered_pdf_review":"pending",
              "files":{},"data_or_model_changes":False}
    for name in ['Ticker_Afterlife_slides.pptx','Ticker_Afterlife_slides.pdf','Ticker_Afterlife_speech.pdf','ticker_afterlife_talk.html']:
        manifest['files'][str((BASE/name).relative_to(ROOT))]=hashlib.sha256((BASE/name).read_bytes()).hexdigest()
    (SESSION/"delivery_manifest_v4.json").write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({"spoken_words":data['total_spoken_words'],"timing":data['timing'],"files":list(manifest['files'])}))


if __name__=='__main__':main()
