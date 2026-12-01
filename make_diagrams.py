# -*- coding: utf-8 -*-
import json, os, subprocess, statistics, zipfile, shutil, math

BASE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(BASE,'Diagramme')
os.makedirs(OUT, exist_ok=True)

CONDS=['Normal','overclock','underclock']
COND_LABEL={'Normal':'Normal (Basis)','overclock':'Übertaktet','underclock':'Untertaktet'}
COND_SHORT={'Normal':'Normal','overclock':'Übertaktet','underclock':'Untertaktet'}
COND_COLOR={'Normal':'#4C78A8','overclock':'#F58518','underclock':'#54A24B'}
DIRECTION={
 'Durchsatz':'Höher ist besser.',
 'Energie pro Token':'Niedriger ist besser.',
 'Qualität':'Höher ist besser.',
 'Leistung':'Niedriger ist besser.',
 'TTFT':'Niedriger ist besser.',
 'Dauer':'Niedriger ist besser.',
 'Effizienz':'Höher ist besser.',
 'CPU':'Niedriger ist besser.',
 'RAM':'Niedriger ist besser.',
 'Gesamtenergie':'Niedriger ist besser.',
 'TPOT':'Niedriger ist besser.',
 'Tokens':'Kontextabhängig (mehr Output).',
 'Energie/korrekte Antwort':'Niedriger ist besser.',
 'Speedup':'Höher ist besser.',
 'Schwierigkeit':'Höher ist besser.',
 'Scatter':'Kontextabhängig.',
 'Energie/Qualität':'Kontextabhängig.',
 'Metriken':'Kontextabhängig.',
}

MODELS=[
 'hf.co/lm-kit/qwen-3-0.6b-instruct-gguf:latest',
 'smollm2:1.7b',
 'qwen2.5:1.5b',
 'llama3.2:3b',
 'phi4-mini:latest',
 'qwen2.5:7b',
 'gemma2:9b',
]
SHORT={
 'hf.co/lm-kit/qwen-3-0.6b-instruct-gguf:latest':'Qwen3 0.6B',
 'smollm2:1.7b':'SmolLM2 1.7B',
 'qwen2.5:1.5b':'Qwen2.5 1.5B',
 'llama3.2:3b':'Llama 3.2 3B',
 'phi4-mini:latest':'Phi-4 mini',
 'qwen2.5:7b':'Qwen2.5 7B',
 'gemma2:9b':'Gemma2 9B',
}

def load(cond):
    with open(os.path.join(BASE,'Daten','json',cond+'.json'), encoding='utf-8') as f:
        return json.load(f)

DATA={c:load(c) for c in CONDS}

def agg(cond, model, key):
    vals=[r[key] for r in DATA[cond] if r['model']==model]
    return statistics.mean(vals) if vals else 0.0

def agg_quality(cond, model):
    vals=[1 if r['quality_correct'] else 0 for r in DATA[cond] if r['model']==model]
    return 100.0*statistics.mean(vals) if vals else 0.0

def esc(s):
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

REGISTRY=[]

def svg_path(folder, fname):
    d=os.path.join(OUT, folder)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, fname+'.svg')

def register(folder, fname, title, category, metric, desc, chart_type):
    dirc=DIRECTION.get(metric,'')
    if dirc and dirc not in desc:
        desc=desc+' '+dirc
    REGISTRY.append({
        'id': folder.lower()+'_'+fname,
        'file': folder+'/'+fname+'.png',
        'svg': folder+'/'+fname+'.svg',
        'folder': folder,
        'name': fname,
        'title': title,
        'cat': category,
        'metric': metric,
        'desc': desc,
        'type': chart_type,
    })

def svg_doc(w,h,parts):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="DejaVu Sans, Liberation Sans, sans-serif">\n'
            '%s\n</svg>\n'%(w,h,w,h,'\n'.join(parts)))

def text(x,y,s,size=12,anchor='start',color='#222',weight='normal',rotate=None):
    t='<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" fill="%s" font-weight="%s"'%(x,y,size,anchor,color,weight)
    if rotate is not None:
        t+=' transform="rotate(%.1f %.1f %.1f)"'%(rotate,x,y)
    t+='>%s</text>'%esc(s)
    return t

def rect(x,y,w,h,fill,color=None,stroke='#888',sw=0,rx=4):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="%d" rx="%d"/>'%(x,y,w,h,fill,stroke,sw,rx)

def line(x1,y1,x2,y2,color='#999',sw=1,dash=None):
    d=' stroke-dasharray="%s"'%dash if dash else ''
    return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%d"%s/>'%(x1,y1,x2,y2,color,sw,d)

def circle(x,y,r,fill,color='#333',sw=1):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%d"/>'%(x,y,r,fill,color,sw)

def write_svg(folder, fname, width, height, parts):
    out=svg_path(folder, fname)
    with open(out,'w') as f:
        f.write(svg_doc(width,height,parts))
    return out

def line_chart(title, xlabel, ylabel, x_labels, series, fname, folder='Linien', width=1000, height=600, fmt='%.1f'):
    margin_left=80; margin_right=40; margin_top=70; margin_bottom=100
    plot_w=width-margin_left-margin_right
    plot_h=height-margin_top-margin_bottom
    allvals=[v for _,_,vals in series for v in vals]
    ymin=min(allvals); ymax=max(allvals)
    if ymin==ymax:
        ymin-=1; ymax+=1
    pad=(ymax-ymin)*0.1
    ymin-=pad; ymax+=pad
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    parts.append(text(width/2,height-15,xlabel,13,'middle','#333'))
    parts.append(text(18,height/2,ylabel,13,'middle','#333','normal',-90))
    for i in range(6):
        v=ymin+(ymax-ymin)*i/5
        y=margin_top+plot_h-(v-ymin)/(ymax-ymin)*plot_h
        parts.append(line(margin_left,y,width-margin_right,y,'#e5e5e5',1))
        parts.append(text(margin_left-8,y+4,fmt%v,9,'end','#555'))
    def xp(i): return margin_left + (i/(len(x_labels)-1) if len(x_labels)>1 else 0.5)*plot_w
    ybase=margin_top+plot_h
    parts.append(line(margin_left,ybase,width-margin_right,ybase,'#333',1.5))
    parts.append(line(margin_left,margin_top,margin_left,ybase,'#333',1.5))
    for i,lab in enumerate(x_labels):
        x=xp(i)
        parts.append(line(x,ybase,x,ybase+5,'#333',1))
        parts.append(text(x,ybase+20,lab,9,'middle','#333','normal',-30))
    for (name,color,vals) in series:
        pts=[(xp(i), margin_top+plot_h-(vals[i]-ymin)/(ymax-ymin)*plot_h) for i in range(len(vals))]
        for i in range(len(pts)-1):
            parts.append(line(pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1],color,2.5))
        for (x,y) in pts:
            parts.append(circle(x,y,4,color,'#fff',1))
    lx=margin_left; ly=height-30
    for idx,(name,color,vals) in enumerate(series):
        x=lx+idx*170
        parts.append(line(x,ly,x+20,ly,color,2.5))
        parts.append(circle(x+10,ly,4,color,'#fff',1))
        parts.append(text(x+26,ly+4,name,10,'start','#333'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

def grouped_bar(title, ylabel, values_func, fname, folder='Balken', fmt='%.1f', y0=None, rotate_xticks=True, width=1100, height=640, groups=None, labels=None, colors=None):
    if groups is None:
        groups=CONDS
    if labels is None:
        labels=[COND_LABEL[g] for g in groups]
    if colors is None:
        colors=[COND_COLOR[g] for g in groups]
    margin_left=90; margin_right=40; margin_top=70; margin_bottom=150
    plot_w=width-margin_left-margin_right
    plot_h=height-margin_top-margin_bottom
    ncat=len(MODELS); ngrp=len(groups)
    group_w=plot_w/ncat
    bar_w=group_w*0.22 if ngrp>=3 else group_w*0.32
    gap=(group_w-bar_w*ngrp)/2
    allvals=[values_func(m,g) for m in MODELS for g in groups]
    ymax=max(allvals)*1.12 if max(allvals)>0 else 1
    ymin=min(allvals)
    if ymin<0:
        ymax=max(ymax,abs(ymin)*1.12)
        if y0 is None: y0=min(0,ymin*1.12)
    if y0 is None:
        y0=0 if min(allvals)>=0 else min(allvals)*1.12
    if ymax==y0: ymax=y0+1
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    parts.append(text(18,height/2,ylabel,13,'middle','#333','normal',-90))
    nticks=5
    for i in range(nticks+1):
        v=y0+(ymax-y0)*i/nticks
        y=margin_top+plot_h - (v-y0)/(ymax-y0)*plot_h
        parts.append(line(margin_left,y,width-margin_right,y,'#e5e5e5',1))
        parts.append(text(margin_left-8,y+4,'%.0f'%v if abs(v)>=10 else fmt%v,10,'end','#555'))
    ybase=margin_top+plot_h
    parts.append(line(margin_left,ybase,width-margin_right,ybase,'#333',1.5))
    parts.append(line(margin_left,margin_top,margin_left,ybase,'#333',1.5))
    for ci,g in enumerate(groups):
        for mi,m in enumerate(MODELS):
            v=values_func(m,g)
            x=margin_left+mi*group_w+gap+ci*bar_w
            bh=(v-y0)/(ymax-y0)*plot_h
            y=ybase-bh
            parts.append(rect(x,y,bar_w,bh,colors[ci],stroke='#ffffff',sw=1,rx=3))
            parts.append(text(x+bar_w/2,y-3,'%.0f'%v if abs(v)>=100 else fmt%v,8,'middle','#333'))
    for mi,m in enumerate(MODELS):
        x=margin_left+mi*group_w+group_w/2
        parts.append(text(x,ybase+14,SHORT[m],10,'end' if rotate_xticks else 'middle','#333','normal',-35 if rotate_xticks else 0))
    lx=margin_left; ly=height-40
    for ci,g in enumerate(groups):
        x=lx+ci*180
        parts.append(rect(x,ly-10,16,16,colors[ci],stroke='#ffffff',sw=1,rx=3))
        parts.append(text(x+22,ly+3,labels[ci],11,'start','#333'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

def grouped_bar_cats(title, ylabel, categories, groups, labels, colors, values_func, fname, folder='Balken', fmt='%.1f', width=1100, height=640, rotate_xticks=True):
    margin_left=90; margin_right=40; margin_top=70; margin_bottom=150
    plot_w=width-margin_left-margin_right
    plot_h=height-margin_top-margin_bottom
    ncat=len(categories); ngrp=len(groups)
    group_w=plot_w/ncat
    bar_w=group_w*0.22 if ngrp>=3 else group_w*0.32
    gap=(group_w-bar_w*ngrp)/2
    allvals=[values_func(cat,g) for cat in categories for g in groups]
    ymax=max(allvals)*1.12 if max(allvals)>0 else 1
    ymin=min(allvals)
    if ymin<0:
        ymax=max(ymax,abs(ymin)*1.12)
        ymin=min(0,ymin*1.12)
    if ymax==ymin: ymax=ymin+1
    y0=min(0,ymin)
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    parts.append(text(18,height/2,ylabel,13,'middle','#333','normal',-90))
    nticks=5
    for i in range(nticks+1):
        v=y0+(ymax-y0)*i/nticks
        y=margin_top+plot_h - (v-y0)/(ymax-y0)*plot_h
        parts.append(line(margin_left,y,width-margin_right,y,'#e5e5e5',1))
        parts.append(text(margin_left-8,y+4,'%.0f'%v if abs(v)>=10 else fmt%v,10,'end','#555'))
    ybase=margin_top+plot_h
    parts.append(line(margin_left,ybase,width-margin_right,ybase,'#333',1.5))
    parts.append(line(margin_left,margin_top,margin_left,ybase,'#333',1.5))
    for ci,g in enumerate(groups):
        for ci2,cat in enumerate(categories):
            v=values_func(cat,g)
            x=margin_left+ci2*group_w+gap+ci*bar_w
            bh=(v-y0)/(ymax-y0)*plot_h
            y=ybase-bh
            parts.append(rect(x,y,bar_w,bh,colors[ci],stroke='#ffffff',sw=1,rx=3))
            parts.append(text(x+bar_w/2,y-3,'%.0f'%v if abs(v)>=100 else fmt%v,8,'middle','#333'))
    for ci2,cat in enumerate(categories):
        x=margin_left+ci2*group_w+group_w/2
        parts.append(text(x,ybase+14,str(cat),10,'end' if rotate_xticks else 'middle','#333','normal',-35 if rotate_xticks else 0))
    lx=margin_left; ly=height-40
    for ci,g in enumerate(groups):
        x=lx+ci*180
        parts.append(rect(x,ly-10,16,16,colors[ci],stroke='#ffffff',sw=1,rx=3))
        parts.append(text(x+22,ly+3,labels[ci],11,'start','#333'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

def scatter(title, xlabel, ylabel, points, fname, folder='Scatter', width=900, height=620):
    margin_left=80; margin_right=40; margin_top=60; margin_bottom=70
    plot_w=width-margin_left-margin_right
    plot_h=height-margin_top-margin_bottom
    xs=[p[0] for p in points]; ys=[p[1] for p in points]
    xmin=min(xs)*0.9; xmax=max(xs)*1.1
    ymin=min(ys)*0.9; ymax=max(ys)*1.1
    if xmin==xmax: xmax=xmin+1
    if ymin==ymax: ymax=ymin+1
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    parts.append(text(width/2,height-15,xlabel,13,'middle','#333'))
    parts.append(text(18,height/2,ylabel,13,'middle','#333','normal',-90))
    for i in range(6):
        v=xmin+(xmax-xmin)*i/5
        x=margin_left+(v-xmin)/(xmax-xmin)*plot_w
        parts.append(line(x,margin_top,x,height-margin_bottom,'#e5e5e5',1))
        parts.append(text(x,height-margin_bottom+16,'%.1f'%v,9,'middle','#555'))
        v2=ymin+(ymax-ymin)*i/5
        y=margin_top+plot_h-(v2-ymin)/(ymax-ymin)*plot_h
        parts.append(line(margin_left,y,width-margin_right,y,'#e5e5e5',1))
        parts.append(text(margin_left-8,y+4,'%.1f'%v2,9,'end','#555'))
    xbase=height-margin_bottom
    parts.append(line(margin_left,xbase,width-margin_right,xbase,'#333',1.5))
    parts.append(line(margin_left,margin_top,margin_left,xbase,'#333',1.5))
    for (xv,yv,label,color,ms) in points:
        x=margin_left+(xv-xmin)/(xmax-xmin)*plot_w
        y=margin_top+plot_h-(yv-ymin)/(ymax-ymin)*plot_h
        parts.append(circle(x,y,ms,color,'#fff',1))
        parts.append(text(x+6,y-6,label,8,'start',color))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

def heatmap(title, matrix, row_labels, col_labels, fname, folder='Heatmap', width=900, height=520):
    margin_left=150; margin_top=70; margin_right=40; margin_bottom=60
    cell_w=(width-margin_left-margin_right)/len(col_labels)
    cell_h=(height-margin_top-margin_bottom)/len(row_labels)
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    for j,cl in enumerate(col_labels):
        x=margin_left+j*cell_w+cell_w/2
        parts.append(text(x,margin_top-10,cl,10,'middle','#333','normal',-30))
    for i,rl in enumerate(row_labels):
        y=margin_top+i*cell_h
        parts.append(text(margin_left-8,y+cell_h/2+4,rl,10,'end','#333'))
        for j in range(len(col_labels)):
            v=matrix[i][j]
            fill='#54A24B' if v>=0.5 else '#E45756'
            x=margin_left+j*cell_w
            parts.append(rect(x+2,y+2,cell_w-4,cell_h-4,fill,stroke='#ffffff',sw=1,rx=4))
            parts.append(text(x+cell_w/2,y+cell_h/2+4,'1' if v>=0.5 else '0',11,'middle','#fff','bold'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

files=[]

files.append(grouped_bar('Durchsatz (Tokens pro Sekunde)','Tokens/s',
    lambda m,c: agg(c,m,'tokens_per_sec'),'01_durchsatz',folder='Balken',fmt='%.1f'))
register('Balken','01_durchsatz','Durchsatz (Tokens pro Sekunde)','Leistung','Durchsatz','Durchsatz (Tokens/s) der 7 Modelle unter Normal, Übertaktet und Untertaktet.','Balkendiagramm')

files.append(grouped_bar('Energie pro Token','Energie (J/Token)',
    lambda m,c: agg(c,m,'energy_per_token_j'),'02_energie_pro_token',folder='Balken',fmt='%.1f'))
register('Balken','02_energie_pro_token','Energie pro Token','Energie','Energie pro Token','Energieverbrauch pro generiertem Token (J/Token).','Balkendiagramm')

files.append(grouped_bar('Antwortqualität (richtige Antworten)','Qualität (%)',
    lambda m,c: agg_quality(c,m),'03_qualitaet',folder='Balken',fmt='%.0f'))
register('Balken','03_qualitaet','Antwortqualität (richtige Antworten)','Qualität','Qualität','Anteil korrekter Antworten (%) pro Modell und Taktungsmodus.','Balkendiagramm')

files.append(grouped_bar('Durchschnittliche Leistungsaufnahme','Leistung (W)',
    lambda m,c: agg(c,m,'avg_power_w'),'04_leistung',folder='Balken',fmt='%.0f'))
register('Balken','04_leistung','Durchschnittliche Leistungsaufnahme','Energie','Leistung','Durchschnittliche Leistungsaufnahme (W) während der Inferenz.','Balkendiagramm')

files.append(grouped_bar('Time to First Token (TTFT)','TTFT (ms)',
    lambda m,c: agg(c,m,'ttft_ms'),'05_ttft',folder='Balken',fmt='%.0f'))
register('Balken','05_ttft','Time to First Token (TTFT)','Latenz','TTFT','Time to First Token – Latenz bis zum ersten ausgegebenen Token (ms).','Balkendiagramm')

files.append(grouped_bar('Gesamtdauer pro Aufgabe','Dauer (s)',
    lambda m,c: agg(c,m,'total_duration_ms')/1000.0,'06_dauer',folder='Balken',fmt='%.1f'))
register('Balken','06_dauer','Gesamtdauer pro Aufgabe','Latenz','Dauer','Gesamtdauer pro Aufgabe (s).','Balkendiagramm')

files.append(grouped_bar('Effizienz (Tokens pro Joule)','Tokens/J',
    lambda m,c: 1.0/agg(c,m,'energy_per_token_j') if agg(c,m,'energy_per_token_j')>0 else 0,'07_effizienz',folder='Balken',fmt='%.3f'))
register('Balken','07_effizienz','Effizienz (Tokens pro Joule)','Effizienz','Effizienz','Effizienz als Tokens pro Joule.','Balkendiagramm')

files.append(grouped_bar('CPU-Auslastung','CPU (%)',
    lambda m,c: agg(c,m,'cpu_usage_pct'),'08_cpu',folder='Balken',fmt='%.0f'))
register('Balken','08_cpu','CPU-Auslastung','Ressourcen','CPU','CPU-Auslastung (%) während der Inferenz.','Balkendiagramm')

files.append(grouped_bar('RAM-Verbrauch','RAM (MB)',
    lambda m,c: agg(c,m,'ram_used_mb'),'09_ram',folder='Balken',fmt='%.0f'))
register('Balken','09_ram','RAM-Verbrauch','Ressourcen','RAM','RAM-Verbrauch (MB) der Modelle.','Balkendiagramm')

files.append(grouped_bar('Gesamtenergie pro Aufgabe','Energie (J)',
    lambda m,c: agg(c,m,'total_energy_joules'),'10_gesamtenergie',folder='Balken',fmt='%.0f'))
register('Balken','10_gesamtenergie','Gesamtenergie pro Aufgabe','Energie','Gesamtenergie','Gesamtenergie pro Aufgabe (J).','Balkendiagramm')

files.append(grouped_bar('Energie pro korrekter Antwort','Energie (J/Antwort)',
    lambda m,c: (agg(c,m,'total_energy_joules')/(agg_quality(c,m)/100.0)) if agg_quality(c,m)>0 else 0,
    '11_energie_pro_korrekt',folder='Balken',fmt='%.0f'))
register('Balken','11_energie_pro_korrekt','Energie pro korrekter Antwort','Effizienz','Energie/korrekte Antwort','Energie pro korrekter Antwort (J/Antwort).','Balkendiagramm')

files.append(grouped_bar('Änderung des Durchsatzes ggü. Normal','Änderung (%)',
    lambda m,g: (agg(g,m,'tokens_per_sec')/agg('Normal',m,'tokens_per_sec')-1)*100.0,
    '19_speedup',fmt='%.1f',groups=['overclock','underclock'],
    labels=['Übertaktet','Untertaktet'],colors=['#F58518','#54A24B'],folder='Balken'))
register('Balken','19_speedup','Änderung des Durchsatzes ggü. Normal','Leistung','Speedup','Änderung des Durchsatzes gegenüber Normal (%).','Balkendiagramm')

files.append(grouped_bar('Gesamttokens pro Aufgabe','Tokens',
    lambda m,c: agg(c,m,'total_tokens'),'24_tokens_gesamt',folder='Balken',fmt='%.0f'))
register('Balken','24_tokens_gesamt','Gesamttokens pro Aufgabe','Leistung','Tokens','Gesamttokens pro Aufgabe.','Balkendiagramm')

difficulties=['Leicht','Mittel','Extrem hart']
files.append(grouped_bar_cats('Qualität nach Schwierigkeit','Qualität (%)',difficulties,CONDS,
    [COND_LABEL[g] for g in CONDS],[COND_COLOR[g] for g in CONDS],
    lambda d,g: 100.0*statistics.mean([1 if r['quality_correct'] else 0 for r in DATA[g] if r['difficulty']==d]) if any(r['difficulty']==d for r in DATA[g]) else 0,
    '25_qualitaet_schwierigkeit',folder='Balken',fmt='%.0f'))
register('Balken','25_qualitaet_schwierigkeit','Qualität nach Schwierigkeit','Qualität','Qualität','Qualität nach Schwierigkeit (Leicht/Mittel/Extrem hart) und Taktungsmodus.','Balkendiagramm')

files.append(grouped_bar('Qualität bei schweren Aufgaben (Extrem hart)','Qualität (%)',
    lambda m,c: 100.0*statistics.mean([1 if r['quality_correct'] else 0 for r in DATA[c] if r['model']==m and r['difficulty']=='Extrem hart']) if any(r['model']==m and r['difficulty']=='Extrem hart' for r in DATA[c]) else 0,
    '15_qualitaet_schwer',folder='Balken',fmt='%.0f'))
register('Balken','15_qualitaet_schwer','Qualität bei schweren Aufgaben (Extrem hart)','Qualität','Qualität','Qualität bei extrem schweren Aufgaben (%).','Balkendiagramm')

# line charts
series_tps=[(COND_LABEL[c],COND_COLOR[c],[agg(c,m,'tokens_per_sec') for m in MODELS]) for c in CONDS]
files.append(line_chart('Durchsatz nach Modell (Linien)','Modell','Tokens/s',
    [SHORT[m] for m in MODELS],series_tps,'20_linie_durchsatz',folder='Linien',fmt='%.1f'))
register('Linien','20_linie_durchsatz','Durchsatz nach Modell (Linien)','Leistung','Durchsatz','Durchsatz nach Modell als Linienvergleich.','Liniendiagramm')

series_en=[(COND_LABEL[c],COND_COLOR[c],[agg(c,m,'energy_per_token_j') for m in MODELS]) for c in CONDS]
files.append(line_chart('Energie pro Token nach Modell (Linien)','Modell','J/Token',
    [SHORT[m] for m in MODELS],series_en,'21_linie_energie',folder='Linien',fmt='%.1f'))
register('Linien','21_linie_energie','Energie pro Token nach Modell (Linien)','Energie','Energie pro Token','Energie pro Token nach Modell als Linienvergleich.','Liniendiagramm')

series_q=[(COND_LABEL[c],COND_COLOR[c],[
    100.0*statistics.mean([1 if r['quality_correct'] else 0 for r in DATA[c] if r['prompt_id']==pid])
    for pid in ['p1','p2','p3','p4','p5','p6','p7']]) for c in CONDS]
files.append(line_chart('Qualität nach Aufgabe (Linien)','Aufgabe (p1–p7)','Qualität (%)',
    ['p1','p2','p3','p4','p5','p6','p7'],series_q,'22_linie_qualitaet',folder='Linien',fmt='%.0f'))
register('Linien','22_linie_qualitaet','Qualität nach Aufgabe (Linien)','Qualität','Qualität','Qualität nach Aufgabe (p1–p7) als Linienvergleich.','Liniendiagramm')

# pareto scatters
for ci,c in enumerate(CONDS):
    pts=[]
    for m in MODELS:
        pts.append((agg(c,m,'energy_per_token_j'), agg_quality(c,m),
                    SHORT[m], COND_COLOR[c], 6))
    fname='%d_pareto_%s'%(12+ci,c.lower())
    files.append(scatter('Energie vs. Qualität – %s'%COND_LABEL[c],
        'Energie pro Token (J)','Qualität (%)',pts,fname,folder='Scatter'))
    register('Scatter',fname,'Energie vs. Qualität – %s'%COND_LABEL[c],'Pareto','Energie/Qualität','Streuung Energie pro Token vs. Qualität im %s-Modus.'%COND_LABEL[c],'Scatterplot')

# extra scatters
pts=[]
for c in CONDS:
    for m in MODELS:
        pts.append((agg(c,m,'energy_per_token_j'), agg(c,m,'tokens_per_sec'), SHORT[m], COND_COLOR[c], 5))
files.append(scatter('Energie vs. Durchsatz','Energie pro Token (J)','Tokens/s',pts,'26_scatter_energie_durchsatz',folder='Scatter'))
register('Scatter','26_scatter_energie_durchsatz','Energie vs. Durchsatz','Pareto','Scatter','Scatterplot: Energie pro Token vs. Durchsatz.','Scatterplot')

pts=[]
for c in CONDS:
    for m in MODELS:
        pts.append((agg(c,m,'avg_power_w'), agg(c,m,'tokens_per_sec'), SHORT[m], COND_COLOR[c], 5))
files.append(scatter('Leistung vs. Durchsatz','Leistung (W)','Tokens/s',pts,'27_scatter_leistung_durchsatz',folder='Scatter'))
register('Scatter','27_scatter_leistung_durchsatz','Leistung vs. Durchsatz','Pareto','Scatter','Scatterplot: Leistung (W) vs. Durchsatz.','Scatterplot')

pts=[]
for c in CONDS:
    for m in MODELS:
        pts.append((agg(c,m,'ttft_ms'), agg(c,m,'total_duration_ms')/1000.0, SHORT[m], COND_COLOR[c], 5))
files.append(scatter('TTFT vs. Gesamtdauer','TTFT (ms)','Dauer (s)',pts,'28_scatter_ttft_dauer',folder='Scatter'))
register('Scatter','28_scatter_ttft_dauer','TTFT vs. Gesamtdauer','Latenz','Scatter','Scatterplot: TTFT vs. Gesamtdauer.','Scatterplot')

pts=[]
for c in CONDS:
    for m in MODELS:
        pts.append((agg(c,m,'cpu_usage_pct'), agg(c,m,'ram_used_mb'), SHORT[m], COND_COLOR[c], 5))
files.append(scatter('CPU vs. RAM','CPU (%)','RAM (MB)',pts,'29_scatter_cpu_ram',folder='Scatter'))
register('Scatter','29_scatter_cpu_ram','CPU vs. RAM','Ressourcen','Scatter','Scatterplot: CPU-Auslastung vs. RAM-Verbrauch.','Scatterplot')

files.append(grouped_bar('Time per Output Token (TPOT)','TPOT (ms/Token)',
    lambda m,c: agg(c,m,'tpot_ms'),'23_tpot',folder='Balken',fmt='%.0f'))
register('Balken','23_tpot','Time per Output Token (TPOT)','Latenz','TPOT','Time per Output Token (TPOT) in ms/Token.','Balkendiagramm')

# heatmaps
for ci,c in enumerate(CONDS):
    mat=[]
    for m in MODELS:
        row=[]
        for pid in ['p1','p2','p3','p4','p5','p6','p7']:
            r=[x for x in DATA[c] if x['model']==m and x['prompt_id']==pid][0]
            row.append(1 if r['quality_correct'] else 0)
        mat.append(row)
    fname='%d_heatmap_%s'%(16+ci,c.lower())
    files.append(heatmap('Qualitäts-Heatmap – %s'%COND_LABEL[c], mat,
        [SHORT[m] for m in MODELS], ['p1','p2','p3','p4','p5','p6','p7'],
        fname,folder='Heatmap'))
    register('Heatmap','%d_heatmap_%s'%(16+ci,c.lower()),'Qualitäts-Heatmap – %s'%COND_LABEL[c],'Heatmap','Qualität','Heatmap der Antwortqualität (Modell × Aufgabe).','Heatmap')



def _interp_color(c1,c2,t):
    def parse(c):
        c=c.lstrip('#')
        return (int(c[0:2],16),int(c[2:4],16),int(c[4:6],16))
    r1,g1,b1=parse(c1); r2,g2,b2=parse(c2)
    return 'rgb(%d,%d,%d)'%(int(r1+(r2-r1)*t),int(g1+(g2-g1)*t),int(b1+(b2-b1)*t))

def heatmap_cont(title, matrix, row_labels, col_labels, fname, folder='Heatmap', width=900, height=520, fmt='%.1f', higher_better=True):
    vals=[v for row in matrix for v in row]
    vmin=min(vals); vmax=max(vals)
    if vmin==vmax: vmax=vmin+1
    margin_left=150; margin_top=70; margin_right=40; margin_bottom=60
    cell_w=(width-margin_left-margin_right)/len(col_labels)
    cell_h=(height-margin_top-margin_bottom)/len(row_labels)
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    for j,cl in enumerate(col_labels):
        x=margin_left+j*cell_w+cell_w/2
        parts.append(text(x,margin_top-10,cl,10,'middle','#333','normal',-30))
    for i,rl in enumerate(row_labels):
        y=margin_top+i*cell_h
        parts.append(text(margin_left-8,y+cell_h/2+4,rl,10,'end','#333'))
        for j in range(len(col_labels)):
            v=matrix[i][j]
            norm=(v-vmin)/(vmax-vmin)
            if not higher_better:
                norm=1-norm
            fill=_interp_color('#E45756','#54A24B',norm)
            x=margin_left+j*cell_w
            parts.append(rect(x+2,y+2,cell_w-4,cell_h-4,fill,stroke='#ffffff',sw=1,rx=4))
            parts.append(text(x+cell_w/2,y+cell_h/2+4,fmt%v,9,'middle','#fff','bold'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')




PALETTE=['#4C78A8','#F58518','#54A24B','#E45756','#72B7B2','#EECA3B','#B279A2','#FF9DA6','#9D755D','#BAB0AC']

def pie_chart(title, labels, values, fname, folder='Kreis', width=720, height=600, donut=False):
    pairs=[(l,v) for l,v in zip(labels,values) if v is not None and v>0]
    if not pairs:
        return None
    labels=[p[0] for p in pairs]; values=[p[1] for p in pairs]
    total=sum(values)
    cx=width/2; cy=height/2+10; r=min(width,height)*0.30
    parts=[]
    parts.append(rect(0,0,width,height,'#ffffff',stroke='#ffffff',sw=0,rx=0))
    parts.append(text(width/2,35,title,18,'middle','#111','bold'))
    start=-math.pi/2
    for i,(lab,v) in enumerate(zip(labels,values)):
        ang=2*math.pi*v/total
        end=start+ang
        x1=cx+r*math.cos(start); y1=cy+r*math.sin(start)
        x2=cx+r*math.cos(end); y2=cy+r*math.sin(end)
        large=1 if ang>math.pi else 0
        parts.append('<path d="M %.1f %.1f L %.1f %.1f A %.1f %.1f 0 %d 1 %.1f %.1f Z" fill="%s" stroke="#fff" stroke-width="1"/>'%(cx,cy,x1,y1,r,r,large,x2,y2,PALETTE[i%len(PALETTE)]))
        if v/total>=0.05:
            mid=start+ang/2
            lx=cx+r*0.62*math.cos(mid); ly=cy+r*0.62*math.sin(mid)
            parts.append(text(lx,ly+4,'%.0f%%'%(v/total*100),9,'middle','#fff','bold'))
        start=end
    if donut:
        parts.append(circle(cx,cy,r*0.55,'#ffffff','#ffffff',0))
    lx=40; ly=height-30
    for idx,lab in enumerate(labels):
        y=ly+ (idx//3)*18 - (len(labels)//3)*9
        x=lx+(idx%3)*230
        parts.append(rect(x,y-10,14,14,PALETTE[idx%len(PALETTE)],stroke='#fff',sw=1,rx=3))
        parts.append(text(x+18,y+2,'%s (%.0f%%)'%(lab,values[idx]/total*100),10,'start','#333'))
    write_svg(folder, fname, width, height, parts)
    return os.path.join(OUT, folder, fname+'.svg')

# ---------- extra line charts for all main metrics ----------
line_metrics=[
 ('tokens_per_sec','Durchsatz','Tokens/s','%.1f',lambda c,m: agg(c,m,'tokens_per_sec')),
 ('energy_per_token_j','Energie pro Token','J/Token','%.1f',lambda c,m: agg(c,m,'energy_per_token_j')),
 ('quality','Qualität','%','%.0f',lambda c,m: agg_quality(c,m)),
 ('ttft_ms','TTFT','ms','%.0f',lambda c,m: agg(c,m,'ttft_ms')),
 ('total_duration_ms','Dauer','ms','%.0f',lambda c,m: agg(c,m,'total_duration_ms')),
 ('avg_power_w','Leistung','W','%.0f',lambda c,m: agg(c,m,'avg_power_w')),
 ('cpu_usage_pct','CPU','%','%.0f',lambda c,m: agg(c,m,'cpu_usage_pct')),
 ('ram_used_mb','RAM','MB','%.0f',lambda c,m: agg(c,m,'ram_used_mb')),
 ('total_tokens','Tokens gesamt','Tokens','%.0f',lambda c,m: agg(c,m,'total_tokens')),
 ('tpot_ms','TPOT','ms/Token','%.0f',lambda c,m: agg(c,m,'tpot_ms')),
 ('efficiency','Effizienz','Tokens/J','%.3f',lambda c,m: (1.0/agg(c,m,'energy_per_token_j') if agg(c,m,'energy_per_token_j')>0 else 0)),
 ('energy_per_correct','Energie pro korrekte Antwort','J/Antwort','%.0f',lambda c,m: (agg(c,m,'total_energy_joules')/(agg_quality(c,m)/100.0)) if agg_quality(c,m)>0 else 0),
]
for key,label,unit,fmt,fn in line_metrics:
    series=[(COND_LABEL[c],COND_COLOR[c],[fn(c,m) for m in MODELS]) for c in CONDS]
    fname='line_extra_'+key
    files.append(line_chart('%s (%s)'%(label,unit),'Modell',unit,[SHORT[m] for m in MODELS],series,fname,folder='Linien',fmt=fmt))
    register('Linien',fname,'%s (%s)'%(label,unit),'Metrik',label,'Liniendiagramm: %s nach Modell und Taktungsmodus.'%label,'Liniendiagramm')

# ---------- extra heatmaps (model x condition) ----------
hm_metrics=[
 ('tokens_per_sec','Durchsatz','Tokens/s','%.1f',True,lambda c,m: agg(c,m,'tokens_per_sec')),
 ('energy_per_token_j','Energie pro Token','J/Token','%.1f',False,lambda c,m: agg(c,m,'energy_per_token_j')),
 ('quality','Qualität','%','%.0f',True,lambda c,m: agg_quality(c,m)),
 ('ttft_ms','TTFT','ms','%.0f',False,lambda c,m: agg(c,m,'ttft_ms')),
 ('total_duration_ms','Dauer','ms','%.0f',False,lambda c,m: agg(c,m,'total_duration_ms')),
 ('avg_power_w','Leistung','W','%.0f',False,lambda c,m: agg(c,m,'avg_power_w')),
 ('cpu_usage_pct','CPU','%','%.0f',False,lambda c,m: agg(c,m,'cpu_usage_pct')),
 ('ram_used_mb','RAM','MB','%.0f',False,lambda c,m: agg(c,m,'ram_used_mb')),
 ('total_tokens','Tokens gesamt','Tokens','%.0f',True,lambda c,m: agg(c,m,'total_tokens')),
 ('tpot_ms','TPOT','ms/Token','%.0f',False,lambda c,m: agg(c,m,'tpot_ms')),
 ('efficiency','Effizienz','Tokens/J','%.3f',True,lambda c,m: (1.0/agg(c,m,'energy_per_token_j') if agg(c,m,'energy_per_token_j')>0 else 0)),
 ('energy_per_correct','Energie pro korrekte Antwort','J/Antwort','%.0f',False,lambda c,m: (agg(c,m,'total_energy_joules')/(agg_quality(c,m)/100.0)) if agg_quality(c,m)>0 else 0),
]
for key,label,unit,fmt,hb,fn in hm_metrics:
    mat=[[fn(c,m) for c in CONDS] for m in MODELS]
    fname='heatmap_extra_'+key
    files.append(heatmap_cont('%s (%s)'%(label,unit), mat, [SHORT[m] for m in MODELS], [COND_SHORT[c] for c in CONDS], fname, folder='Heatmap', fmt=fmt, higher_better=hb))
    register('Heatmap',fname,'%s (%s)'%(label,unit),'Metrik',label,'Heatmap: %s (Modell × Taktungsmodus).'%label,'Heatmap')

# ---------- donut / ring diagrams ----------
for c in CONDS:
    vals=[agg(c,m,'total_tokens') for m in MODELS]
    fname='donut_tokens_'+c.lower()
    f=pie_chart('Token-Anteil – %s'%COND_LABEL[c],[SHORT[m] for m in MODELS],vals,fname,folder='Kreis',donut=True)
    if f:
        files.append(f); register('Kreis',fname,'Token-Anteil – %s'%COND_LABEL[c],'Anteile','Tokens','Ringdiagramm: Token-Anteil pro Modell.','Kreisdiagramm')
    vals=[agg(c,m,'total_energy_joules') for m in MODELS]
    fname='donut_energy_'+c.lower()
    f=pie_chart('Energie-Anteil – %s'%COND_LABEL[c],[SHORT[m] for m in MODELS],vals,fname,folder='Kreis',donut=True)
    if f:
        files.append(f); register('Kreis',fname,'Energie-Anteil – %s'%COND_LABEL[c],'Anteile','Energie','Ringdiagramm: Energie-Anteil pro Modell.','Kreisdiagramm')

# convert to png
magick=shutil.which('magick')
if not magick:
    raise RuntimeError('ImageMagick (magick) not found on PATH')
for svg in files:
    png=svg.replace('.svg','.png')
    subprocess.run([magick,'-density','180',svg,png],check=True)
    print('created',os.path.basename(svg))

# manifest
import json as _json
with open(os.path.join(OUT,'data.js'),'w') as f:
    f.write('const diagramData=')
    f.write(_json.dumps(REGISTRY, ensure_ascii=False))
    f.write(';\n')

# zip
zip_tmp='/tmp/scratchpad/diagramme.zip'
os.makedirs('/tmp/scratchpad',exist_ok=True)
with zipfile.ZipFile(zip_tmp,'w',zipfile.ZIP_DEFLATED) as z:
    for root,_,fnames in os.walk(OUT):
        for fn in fnames:
            if fn=='diagramme.zip': continue
            fp=os.path.join(root,fn)
            arc=os.path.relpath(fp,OUT)
            z.write(fp,arc)
shutil.move(zip_tmp, os.path.join(OUT,'diagramme.zip'))
print('done',len(files),'charts', 'registry',len(REGISTRY))
