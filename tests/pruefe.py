# pruefe.py: prueft die von tools/baue.py erzeugte Mod gegen die Vorlagen des Grundspiels und die Rezeptdatei
# Aufruf: python -I -X utf8 tests/pruefe.py [--rezepte <json>]
import argparse, copy, filecmp, json, os, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = 'C:/GameServer/LS25/data'
arg = argparse.ArgumentParser()
arg.add_argument('--rezepte', default=os.path.join(W, 'config', 'rezepte.json'))
ARG = arg.parse_args()
CFG = json.load(open(os.path.join(W, 'config', 'hofmarke.json'), encoding='utf8'))
ERSATZ = json.load(open(os.path.join(W, 'config', 'rezepte-ersatz.json'), encoding='utf8'))
ALLE = [r for r in json.load(open(ARG.rezepte, encoding='utf8')) if r.get('mod') == 'FS25_Hofmarke' and r['id'] not in {e['id'] for e in ERSATZ}] + ERSATZ
XML = [r for r in ALLE if r['weg'] == 'xml']
FEHLER = []
def pruefe(ok, *text):
    if not ok: FEHLER.append(' '.join(str(t) for t in text))
def lies(rel): return ET.parse(os.path.join(W, rel)).getroot()
def spiel(pfad): return ET.parse(pfad.replace('$data', DATA)).getroot()

GRUNDSPIEL = {f.get('name') for f in spiel('$data/maps/maps_fillTypes.xml').iter('fillType') if f.get('name')}
HUD = {i.get('hud') for i in spiel('$data/maps/maps_fillTypes.xml').iter('image') if i.get('hud')}
HM = [s['name'] for s in CFG['sorten']]
ERLAUBT_NEU = ('production', 'inputs', 'input', 'outputs', 'output', 'capacity', 'fillType', 'function', 'spawnPlace')

def schritte(pfad):
    # 'a.b(2).c#x' -> [('a',0),('b',2),('c',0)], 'x'
    elemente, _, attr = pfad.partition('#')
    aus = []
    for s in elemente.split('.'):
        m = re.fullmatch(r'(\w+)(?:\((\d+)\))?', s)
        aus.append((m.group(1), int(m.group(2) or 0)))
    return aus, attr

def finde(wurzel, teile, anlegen, pfad):
    knoten = wurzel
    for tag, i in teile[1:]:
        kinder = knoten.findall(tag)
        if i < len(kinder):
            knoten = kinder[i]
        elif anlegen and i == len(kinder) and (tag in ERLAUBT_NEU or knoten.tag in ('storeData', 'functions')):
            knoten = ET.SubElement(knoten, tag)
        else:
            return None
    return knoten

def wende_an(rel):
    # Vorlage + <remove>/<set> der Mod = das, was das Spiel laedt; jeder Pfad muss passen
    root = lies(rel)
    basis = copy.deepcopy(spiel(root.find('parentFile').get('xmlFilename')))
    for befehl in root.find('parentFile/attributes'):
        teile, attr = schritte(befehl.get('path'))
        if befehl.tag == 'remove':
            ziel, eltern = finde(basis, teile, False, rel), finde(basis, teile[:-1], False, rel)
            pruefe(ziel is not None, rel, 'remove ohne Ziel:', befehl.get('path'))
            if ziel is not None: eltern.remove(ziel)
        else:
            pruefe(befehl.tag == 'set', rel, 'unbekannter Befehl', befehl.tag)
            ziel = finde(basis, teile, True, rel)
            pruefe(ziel is not None, rel, 'set-Pfad passt nicht zur Vorlage:', befehl.get('path'))
            if ziel is None: continue
            if attr: ziel.set(attr, befehl.get('value'))
            else: ziel.text = befehl.get('value')
    return root, basis

# 1. jede XML wohlgeformt
dateien = [os.path.relpath(os.path.join(o, f), W).replace('\\', '/') for o, _, fs in os.walk(W) for f in fs if f.endswith('.xml') and '.git' not in o and 'dist' not in o]
for d in dateien:
    try: lies(d)
    except ET.ParseError as e: pruefe(False, d, 'nicht wohlgeformt', e)

texte = {sp: {t.get('name'): t.get('text') for t in lies('l10n/translation_%s.xml' % sp).iter('text')} for sp in ('de', 'en')}
pruefe(set(texte['de']) == set(texte['en']), 'Sprachen haben verschiedene Schluessel:', set(texte['de']) ^ set(texte['en']))

# 2. Gebaeude
pruefe(len(CFG['gebaeude']) == 16, '16 Gebaeude erwartet')
pruefe(not [v for k, v in texte['de'].items() if k.startswith('hm_building_') and re.search(r'produkte Produktion', v)], 'Produktname ohne Bindestrich (x-Produktion)')
NEU = [g for g in CFG['gebaeude'] if g.get('ersatz')]
pruefe(len(NEU) == 8 and len({g['basis'] for g in CFG['gebaeude']}) == 16, '8 Ersatzgebaeude, jedes Modell nur einmal')
linien_gesamt = grund_gesamt = 0
for g in CFG['gebaeude']:
    k = g['id']; rel = 'placeables/%s.xml' % k
    root, fertig = wende_an(rel)
    for el in root.iter():
        for v in list(el.attrib.values()) + [el.text or '']:
            for key in re.findall(r'\$l10n_(\w+)', v):
                pruefe(key in texte['de'] or not key.startswith('hm_'), rel, 'Text fehlt:', key)
    for el in fertig.iter():
        for n, v in el.attrib.items(): pruefe(not v.startswith('data/'), rel, 'Verweis ohne $ sucht im Mod-Ordner:', el.tag, n, v)
    pruefe(root.findtext('storeData/brand') == CFG['marke'], rel, 'Marke')
    pruefe(root.findtext('storeData/price') == str(g['preis']), rel, 'Preis')
    bild = root.findtext('storeData/image')
    echt = bild.replace('$data', DATA) if bild.startswith('$data') else os.path.join(W, bild)
    pruefe(os.path.exists(echt) or os.path.exists(os.path.splitext(echt)[0] + '.dds'), rel, 'Bild fehlt:', bild)
    xml_linien = sorted((r for r in XML if r['file'] == 'fs25_hofmarke/' + rel), key=lambda r: not r.get('grundlinie'))
    pp = fertig.find('productionPoint')
    if g['typ'] != 'productionPoint':
        pruefe(not xml_linien, k, 'Linien an einem Gebaeude ohne Produktion')
        continue
    linien = pp.findall('productions/production')
    lager = {c.get('fillType'): float(c.get('capacity')) for c in pp.findall('storage/capacity')}
    pruefe(len(linien) == len(xml_linien), k, 'Linienzahl', len(linien), len(xml_linien))
    pruefe(pp.find('productions').get('sharedThroughputCapacity') == 'true', k, 'Takt nicht geteilt')
    linien_gesamt += len(linien); grund = [r for r in xml_linien if r.get('grundlinie')]; grund_gesamt += len(grund)
    pruefe(len(grund) == 1 and linien and linien[0].get('id') == grund[0]['id'], k, 'genau eine Grundlinie, zuerst')
    def nimmt(tag, sorte):
        t = pp.find('sellingStation/' + tag)
        return t is not None and sorte in (t.get('fillTypes') or '').split()
    plaetze = pp.findall('palletSpawner/spawnPlaces/spawnPlace')
    for p, r in zip(linien, xml_linien):
        pruefe(p.get('id') == r['id'] and p.get('name') == '%s' and p.get('params') == '$l10n_hm_line_' + r['id'], k, 'Kennung/Name', p.get('id'))
        pruefe(abs(float(p.get('cyclesPerHour')) - r['cycles']) < 1e-3 and abs(float(p.get('costsPerActiveHour')) - r['costs']) < 1e-3, r['id'], 'Takt oder Kosten')
        for art in ('inputs', 'outputs'):
            ist = [(e.get('fillType'), float(e.get('amount'))) for e in p.find(art)]
            pruefe(ist == [(f, m) for f, m, _ in r[art]], r['id'], art, ist)
            for f, m, a in r[art]:
                pruefe(f in GRUNDSPIEL or f in HM, r['id'], 'Sorte weder Grundspiel noch HM:', f)
                pruefe(lager.get(f, 0) >= m * r['cycles'] * 72, r['id'], 'Lager zu klein:', f)
        for f, m, a in r['inputs']:
            if a == 'Palette': pruefe(nimmt('palletTrigger', f), r['id'], 'keine Palettenannahme', f)
            elif a == 'Holz': pruefe(nimmt('woodTrigger', f), r['id'], 'keine Holzannahme', f)
            elif f == 'STRAW': pruefe(nimmt('baleTrigger', f) or nimmt('unloadTrigger', f), r['id'], 'keine Strohannahme')
            else: pruefe(nimmt('unloadTrigger', f), r['id'], 'keine Schuettgutannahme', f)
        for f, m, a in r['outputs']:
            if a == 'Palette':
                pruefe(pp.find('palletSpawner') is not None, r['id'], 'keine Palettenausgabe')
                pruefe(any(q.get('fillTypes') is None or f in q.get('fillTypes').split() for q in plaetze), r['id'], 'kein Palettenplatz fuer', f)
            else:
                lt = pp.find('loadingStation/loadTrigger')
                pruefe(lt is not None and f in lt.get('fillTypes').split(), r['id'], 'keine lose Ausgabe fuer', f)
    lt = pp.find('loadingStation/loadTrigger')
    if lt is not None:
        aus = {f for r in xml_linien for f, _, a in r['outputs'] if a != 'Palette'}
        pruefe(set((lt.get('fillTypes') or '').split()) == aus or k != 'futterkueche', k, 'Verladung nur mit gelagerten Sorten', lt.get('fillTypes'), aus)
    wt = pp.find('sellingStation/woodTrigger')
    pruefe(wt is None or wt.get('fillTypes') == ('WOOD' if any(a == 'Holz' for r in xml_linien for _, _, a in r['inputs']) else ''), k, 'Holztrigger falsch')
pruefe(linien_gesamt == 39 + len(ERSATZ) and grund_gesamt == 15, '%d Linien und 15 Grundlinien erwartet:' % (39 + len(ERSATZ)), linien_gesamt, grund_gesamt)

def palette_liter(sorte):
    p = next(f for f in spiel('$data/maps/maps_fillTypes.xml').iter('fillType') if f.get('name') == sorte).find('pallet')
    datei = None if p is None else p.get('filename')
    while datei:
        r = spiel(datei)
        menge = [u.get('capacity') for u in r.iter('fillUnit') if u.get('capacity')]
        if menge: return float(menge[0])
        datei = r.find('parentFile').get('xmlFilename')
    return 0    # keine Palette (Baumwolle kommt in Ballen)

# 2b. Ersatzgebaeude: Erloes-Regel, Durchsatz, Ausgabe lagerbar, Kennungen, kein Kreislauf
SPIEL = {f.get('name'): f for f in spiel('$data/maps/maps_fillTypes.xml').iter('fillType') if f.get('name')}
PREIS = {n: float(f.find('economy').get('pricePerLiter')) for n, f in SPIEL.items() if f.find('economy') is not None}
PREIS.update({s['name']: s['preis'] for s in CFG['sorten']})
alle_ids = [r['id'] for r in json.load(open(ARG.rezepte, encoding='utf8')) if r['id'] not in {e['id'] for e in ERSATZ}] + [e['id'] for e in ERSATZ]
pruefe(len(alle_ids) == len(set(alle_ids)), 'Rezept-Kennung doppelt:', sorted({i for i in alle_ids if alle_ids.count(i) > 1}))
for g in NEU:
    zeilen = [r for r in ERSATZ if r['file'] == 'fs25_hofmarke/placeables/%s.xml' % g['id']]
    pruefe(1 <= len(zeilen) <= 12, g['id'], 'Anzahl Rezepte', len(zeilen))
    for r in zeilen:
        ein = sum(PREIS[f] * m for f, m, _ in r['inputs']); aus = sum(PREIS[f] * m for f, m, _ in r['outputs'])
        pruefe(aus >= 1.25 * ein, r['id'], 'Erloes unter 1,25-fach:', round(aus / ein, 2))
        # die Balance des Servers laesst die grossen Fabriken bis etwa 2000 l je Stunde laufen, billige Rohstoffe brauchen mehr
        pruefe(sum(m for _, m, _ in r['inputs']) * r['cycles'] <= 3000, r['id'], 'mehr als 3000 l Rohstoff je Stunde')
        gewinn = (aus - ein) * r['cycles'] - r['costs']
        pruefe(0 < gewinn <= 1.35 * g['preis'] / (24 * 18), r['id'], 'Gewinn je Stunde ausserhalb der Spanne:', round(gewinn))
        for f, _, a in r['outputs']:
            pruefe(a == 'Palette' and SPIEL[f].find('pallet') is not None, r['id'], 'Ausgabe hat keine Palette:', f)
    gewinne = sorted(sum(PREIS[f] * m * r['cycles'] for f, m, _ in r['outputs']) - sum(PREIS[f] * m * r['cycles'] for f, m, _ in r['inputs']) - r['costs'] for r in zeilen)
    mitte = (gewinne[(len(gewinne) - 1) // 2] + gewinne[len(gewinne) // 2]) / 2
    pruefe(14 <= g['preis'] / mitte / 24 <= 24, g['id'], 'typisches Rezept nicht in 14 bis 24 Monaten bezahlt:', round(g['preis'] / mitte / 24, 1))
    # Lager: 4 Spieltage Zutaten, 3 Spieltage Ausgabe, mindestens eine uebliche Fuhre
    voll = {c.get('fillType'): float(c.get('capacity')) for c in wende_an('placeables/%s.xml' % g['id'])[1].findall('productionPoint/storage/capacity')}
    for r in zeilen:
        for stunden, art_liste in ((96, r['inputs']), (72, r['outputs'])):
            for f, m, a in art_liste:
                if a == 'Palette':
                    fuhre = 6 * palette_liter(f) or 20000
                else:
                    fuhre = 15000 if f.endswith('MILK') else 20000
                pruefe(voll.get(f, 0) >= max(m * r['cycles'] * stunden, fuhre), r['id'], 'Lager unter Bedarf oder Fuhre:', f, voll.get(f))
for e in ERSATZ:
    pruefe(any(e['file'] == 'fs25_hofmarke/placeables/%s.xml' % g['id'] for g in NEU), e['id'], 'Rezept ohne Ersatzgebaeude')
# Kreislauf: ueber alle Rezepte der Mod darf keine Ware auf irgendeinem Weg wieder zu sich selbst werden
kanten = {}
for r in ERSATZ + [r for r in json.load(open(ARG.rezepte, encoding='utf8'))]:
    for f, _, _ in r['inputs']: kanten.setdefault(f, set()).update(o for o, _, _ in r['outputs'])
def erreichbar(von):
    offen, da = list(kanten.get(von, ())), set()
    while offen:
        x = offen.pop()
        if x not in da: da.add(x); offen += kanten.get(x, ())
    return da
kreise = sorted(f for f in kanten if f in erreichbar(f))
pruefe(not kreise, 'Rezepte laufen im Kreis:', kreise)

# 3. Hofladen
_, fertig = wende_an('placeables/hofladen.xml')
ss = fertig.find('sellingStation')
faktor = {e.get('name'): (e.get('priceScale'), e.get('supportsGreatDemand')) for e in ss.findall('fillType')}
pruefe(faktor == {n: ('1.125', 'false') for n in HM + ['AGEGOATCHEESE', 'GORGONZOLA']}, 'Hofladen: Sortenfaktoren', faktor)
for tag in ('unloadTrigger', 'palletTrigger'):
    t = ss.find(tag)
    pruefe(t.get('fillTypeCategories') == 'SELLINGSTATION_PRODUCTSFOOD SELLINGSTATION_PRODUCTS', tag, 'Kategorien')
    pruefe(set(t.get('fillTypes').split()) == set(HM) | {'FISH', 'FIREWOOD', 'CANOLAMEAL', 'CORNGLUTENMEAL', 'CHARCOAL'}, tag, 'Sorten')
    pruefe(t.get('priceScale') == '1.2', tag, 'Triggerfaktor der Vorlage')

# 4. Sorten und Paletten
pruefe(len(CFG['sorten']) == 14, '14 Sorten erwartet')
ft = lies('fillTypes.xml')
sorten = {f.get('name'): f for f in ft.iter('fillType')}
pruefe(set(sorten) == set(HM), 'Sortenliste')
for s in CFG['sorten']:
    n = s['name']; datei = 'pallets/%s.xml' % n[3:].lower()
    pruefe(s['hud'] in HUD, n, 'HUD-Bild nicht im Grundspiel:', s['hud'])
    # Saisonkurve: jede Ware hat eine, der Jahresdurchschnitt bleibt wie in 1.0.0, die Spanne bleibt in der des Grundspiels (Stoff 0,77 bis 1,29)
    m = s.get('monate', []); vorher = {'HM_FARMBASKET': 12.08, 'HM_FARMBEER': 12.24, 'HM_SPIRIT': 12.10, 'HM_WINE': 12.10, 'HM_PELLETS': 12.60}.get(n, 12)
    pruefe(len(m) == 12 and max(m) - min(m) >= 0.15, n, 'keine sichtbare Saisonkurve')
    pruefe(abs(sum(m) - vorher) < 1e-6, n, 'Jahresdurchschnitt', sum(m))
    pruefe(max(m) / min(m) <= 1.29 / 0.74, n, 'Monatsspanne')
    pruefe([(int(x.get('period')), float(x.get('value'))) for x in sorten[n].iter('factor')] == list(enumerate(m, 1)), n, 'Kurve nicht in fillTypes.xml')
    f = sorten[n]
    pruefe(f.get('isPalletType') == 'true' and f.get('showOnPriceTable') == 'true', n, 'Merker')
    pruefe(float(f.find('economy').get('pricePerLiter')) == s['preis'], n, 'Preis')
    pruefe(f.find('pallet').get('filename') == datei, n, 'Palettendatei')
    pruefe(('SELLINGSTATION_PRODUCTSFOOD' in s['kategorie'] or 'SELLINGSTATION_PRODUCTS' in s['kategorie']) and 'PRODUCT' in s['kategorie'].split(), n, 'Kategorien')
    root, fertig = wende_an(datei)
    unit = fertig.find('fillUnit/fillUnitConfigurations/fillUnitConfiguration/fillUnits/fillUnit')
    pruefe(unit.get('fillTypes') == n and unit.get('startFillType') == n and unit.get('capacity') == '1000', n, 'Palette falsch')
    # FillUnit laedt nur mit GENAU einem von beiden (sonst hat die Palette keine Fuell-Einheit)
    pruefe(unit.get('fillTypeCategories') is None, n, 'Vorlage hat fillTypeCategories: Palette laedt nicht')
    # eine Pfand-Gutschrift der Vorlage waere beim Leeren unserer Ware Geld aus dem Nichts
    einheiten = fertig.find('fillUnit/fillUnitConfigurations/fillUnitConfiguration/fillUnits')
    pruefe(float(einheiten.get('removeVehicleReward', 0)) == 0, n, 'Palette zahlt beim Leeren', einheiten.get('removeVehicleReward'))
    pruefe(os.path.exists(root.findtext('storeData/image').replace('$data', DATA).replace('.png', '.dds')) or os.path.exists(root.findtext('storeData/image').replace('$data', DATA)), n, 'Palettenbild')
for kat in ft.iter('fillTypeCategory'):
    pruefe(all(x in HM for x in kat.text.split()), 'Kategorie mit fremder Sorte')
# auch die Zeilen in fremden Gebaeuden (z. B. Pellets brennen Ziegel)
braucht = {f for r in json.load(open(ARG.rezepte, encoding='utf8')) for f, _, _ in r['inputs'] + r['outputs'] if f.startswith('HM_')}
pruefe(braucht <= set(HM), 'Rezepte nennen unbekannte HM-Sorten:', braucht - set(HM))
pruefe(set(HM) <= braucht, 'Sorten ohne Rezept:', set(HM) - braucht)

# 5. modDesc
md = lies('modDesc.xml')
pruefe(md.get('descVersion') == '114' and md.findtext('version') == '1.2.0.0', 'Version')
pruefe([d.text for d in md.findall('dependencies/dependency')] == ['FS25_ServerRules'], 'Abhaengigkeit')
items = [i.get('xmlFilename') for i in md.iter('storeItem')]
pruefe(items == ['placeables/%s.xml' % g['id'] for g in CFG['gebaeude']] + ['pallets/%s.xml' % n[3:].lower() for n in HM], 'storeItems')
pruefe(all(os.path.exists(os.path.join(W, i)) for i in items), 'storeItem ohne Datei')
for o, ext in (('placeables', CFG['gebaeude']), ('pallets', CFG['sorten'])):
    pruefe(len(os.listdir(os.path.join(W, o))) == len(ext), o, 'alte Dateien uebrig')
pruefe(os.path.exists(os.path.join(W, md.findtext('iconFilename'))), 'Symbol fehlt')

# 6. Texte und Laengen (Bauplan 6.2)
for sp, t in texte.items():
    for key, v in t.items():
        # die Ersatzgebaeude behalten die Namen, die die Spieler kennen (bis 33 Zeichen)
        if key.startswith('hm_building_'): pruefe(len(v) <= (33 if key[12:] in {g['id'] for g in NEU} else 28), sp, key, 'Name zu lang', len(v))
        if key.startswith('hm_function_'): pruefe(len(v) <= 140, sp, key, 'Gebaeudetext zu lang', len(v))
        if key.startswith('hm_function_'): pruefe(len(re.findall(r'\.(?: |$)', v)) == 2, sp, key, 'genau zwei Saetze erwartet')
        if key.startswith('hm_line_'): pruefe(len(v) <= 36 and v.startswith('+ '), sp, key, 'Rezeptname', len(v), v)
pruefe(sum(k.startswith('hm_line_') for k in texte['de']) == 39 + len(ERSATZ), '%d Linientexte erwartet' % (39 + len(ERSATZ)))

# 7. zweimal bauen ergibt dieselben Dateien
ERZEUGT = ['modDesc.xml', 'fillTypes.xml', 'l10n/translation_de.xml', 'l10n/translation_en.xml'] + ['placeables/%s.xml' % g['id'] for g in CFG['gebaeude']] + ['pallets/%s.xml' % n[3:].lower() for n in HM]
tmp = tempfile.mkdtemp()
try:
    for name in ('config', 'tools'): shutil.copytree(os.path.join(W, name), os.path.join(tmp, name))
    for _ in range(2):
        subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(tmp, 'tools', 'baue.py'), '--rezepte', os.path.abspath(ARG.rezepte)], check=True, capture_output=True)
        anders = [f for f in ERZEUGT if not filecmp.cmp(os.path.join(tmp, f), os.path.join(W, f), shallow=False) and open(os.path.join(tmp, f), 'rb').read() != open(os.path.join(W, f), 'rb').read().replace(b'\r\n', b'\n')]
        pruefe(not anders, 'Neu gebaut weicht ab:', anders)
finally:
    shutil.rmtree(tmp)

for f in FEHLER: print('FEHLER', f)
print('%d Dateien, %d Linien, %d Grundlinien, %d Sorten: %s' % (len(dateien), linien_gesamt, grund_gesamt, len(HM), '%d Fehler' % len(FEHLER) if FEHLER else 'alles in Ordnung'))
sys.exit(1 if FEHLER else 0)
