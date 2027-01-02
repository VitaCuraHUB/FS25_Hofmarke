# baue.py: erzeugt placeables/*.xml, pallets/*.xml, fillTypes.xml und l10n/*.xml aus config/hofmarke.json
# Die Linien der eigenen Gebaeude kommen aus den Rezeptdateien (alle Zeilen mit mod = FS25_Hofmarke und weg = xml).
# Aufruf: python -I -X utf8 tools/baue.py [--rezepte <json> [--uebernimm]]   (Ausgabe ist wiederholbar gleich)
import argparse, json, math, os, sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr as qa, escape as es
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(W, 'config', 'hofmarke.json'), encoding='utf8'))
arg = argparse.ArgumentParser()
arg.add_argument('--rezepte', default=os.path.join(W, 'config', 'rezepte.json'), help='Rezeptdatei; ohne Angabe die eigene Kopie')
arg.add_argument('--uebernimm', action='store_true', help='Zeilen dieser Mod aus --rezepte nach config/rezepte.json kopieren')
ARG = arg.parse_args()
QUELLE = json.load(open(ARG.rezepte, encoding='utf8'))
# die Ersatzgebaeude haben ihre Zeilen in config/rezepte-ersatz.json: --uebernimm ruehrt diese Datei nie an
ERSATZ = json.load(open(os.path.join(W, 'config', 'rezepte-ersatz.json'), encoding='utf8'))
ALLE = [r for r in QUELLE if r.get('mod') == 'FS25_Hofmarke' and r['id'] not in {e['id'] for e in ERSATZ}] + ERSATZ
# eigene Kopie: alle Zeilen dieser Mod und die, die anderswo eine unserer Sorten machen oder brauchen
KOPIE = [r for r in QUELLE if r.get('mod') == 'FS25_Hofmarke' or any(w[0].startswith('HM_') for w in r['inputs'] + r['outputs'])]
if ARG.uebernimm:
    open(os.path.join(W, 'config', 'rezepte.json'), 'w', encoding='utf8', newline='\n').write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in KOPIE) + '\n]\n')
def schreibe(rel, t):
    p = os.path.join(W, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf8', newline='\n').write(t)
DATA = 'C:/GameServer/LS25/data'
def basis_anzahl(datei, pfad):
    # wie viele Eintraege hat die Liste in der Grundspiel-XML? (nur lesen)
    return len(ET.parse(datei.replace('$data', DATA)).getroot().findall(pfad))
KOPF = '<?xml version="1.0" encoding="utf-8" standalone="no" ?>\n'
SPEICHER = ''.join('        <%s>0</%s>\n' % (n, n) for n in ('vertexBufferMemoryUsage', 'indexBufferMemoryUsage', 'textureMemoryUsage', 'audioMemoryUsage', 'instanceVertexBufferMemoryUsage', 'instanceIndexBufferMemoryUsage'))
STUNDEN = 72    # so lange reicht ein volles Lager (wie lager() in scripts/hub/zusatzrezepte.py des Servers)
def lager(menge, takt, art):
    v = max(menge * takt * STUNDEN, menge * 3, 10000 if art in ('Schuettgut', 'Tank') else 2000)
    return int(math.ceil(v / 500.0) * 500)
def palette_liter(sorte):
    # Fuellmenge der Grundspiel-Palette dieser Sorte
    f = next(f for f in ET.parse(DATA + '/maps/maps_fillTypes.xml').getroot().iter('fillType') if f.get('name') == sorte)
    if f.find('pallet') is None: return 0    # z. B. Baumwolle: kommt in Ballen
    datei = f.find('pallet').get('filename')
    while True:
        r = ET.parse(datei.replace('$data', DATA)).getroot()
        menge = [u.get('capacity') for u in r.iter('fillUnit') if u.get('capacity')]
        if menge: return float(menge[0])
        datei = r.find('parentFile').get('xmlFilename')
def lager_ersatz(sorte, zeilen):
    # Ersatzgebaeude: Zutaten fuer 4 Spieltage, Ausgaben fuer 3, mindestens eine uebliche Fuhre
    v = 0
    for l in zeilen:
        for stunden, liste in ((96, l['inputs']), (72, l['outputs'])):
            for f, m, art in liste:
                if f != sorte: continue
                fuhre = 6 * palette_liter(f) or 20000 if art == 'Palette' else 15000 if f.endswith('MILK') else 20000
                v = max(v, m * l['cycles'] * stunden, fuhre)
    return int(math.ceil(v / 500.0) * 500)
def linien_von(g):
    # Zeilen dieses Gebaeudes: die eigenen Linien (Grundlinie zuerst) und alle, die fuers Lager zaehlen
    zeilen = [r for r in ALLE if r['file'] == 'fs25_hofmarke/placeables/%s.xml' % g['id']]
    xml = sorted((r for r in zeilen if r['weg'] == 'xml'), key=lambda r: not r.get('grundlinie'))
    if g['typ'] == 'productionPoint' and (not xml or not xml[0].get('grundlinie')):
        sys.exit('%s: keine Grundlinie in %s' % (g['id'], ARG.rezepte))
    return xml, zeilen
def bild_der_palette(datei):
    return ET.parse(datei.replace('$data', DATA)).getroot().findtext('storeData/image')
def bild_des_gebaeudes(g):
    return g.get('bild') or ET.parse(g['basis'].replace('$data', DATA)).getroot().findtext('storeData/image')
def ohne_dollar(basis):
    # manche Vorlage nennt eine Datei ohne "$": im Grundspiel passt das, in einer Mod sucht das Spiel dann im Mod-Ordner (Deko der Tischlerei)
    fund = []
    def geh(el, pfad):
        for n, v in el.attrib.items():
            if v.startswith('data/'): fund.append((pfad + '#' + n, '$' + v))
        if (el.text or '').strip().startswith('data/'): fund.append((pfad, '$' + el.text.strip()))
        zahl_je = {}
        for kind in el:
            if not isinstance(kind.tag, str): continue
            i = zahl_je.get(kind.tag, 0); zahl_je[kind.tag] = i + 1; geh(kind, '%s.%s(%d)' % (pfad, kind.tag, i))
    geh(ET.parse(basis.replace('$data', DATA)).getroot(), 'placeable')
    return fund
def zahl(v): return ('%.4f' % v).rstrip('0').rstrip('.')
def setz(path, wert): return '            <set path=%s value=%s/>\n' % (qa(path), qa(str(wert)))
texte = {'de': {}, 'en': {}}
def text(key, de, en): texte['de'][key], texte['en'][key] = de, en; return '$l10n_' + key

for g in S['gebaeude']:
    k = g['id']; linien, alle = linien_von(g); bild = bild_des_gebaeudes(g); name = text('hm_building_' + k, g['de'], g['en'])
    fkt = text('hm_function_' + k, g['de_text'], g['en_text'])
    a = setz('placeable.storeData.name', name) + setz('placeable.storeData.price', g['preis']) + setz('placeable.storeData.functions.function', fkt)
    # manche Vorlagen stehen nur auf der Karte: nicht im Shop, nicht abreissbar, nicht verkaeuflich
    a += setz('placeable.storeData.showInStore', 'true') + setz('placeable.storeData.canBeSold', 'true')
    a += ''.join(setz(p, w) for p, w in ohne_dollar(g['basis']) if not p.startswith('placeable.storeData'))
    if basis_anzahl(g['basis'], 'base/canBeDeleted'): a += setz('placeable.base.canBeDeleted', 'true')
    # Produktionsgebaeude: geerbte Linien und Lager bis auf Index 0 entfernen (von hinten; clearList leert zu viel, Probe P3), Rest setzen
    if g['typ'] == 'productionPoint':
        for liste in ('productionPoint/productions/production', 'productionPoint/storage/capacity'):
            pfad = 'placeable.' + liste.replace('/', '.')
            a += ''.join('            <remove path=%s/>\n' % qa('%s(%d)' % (pfad, i)) for i in range(basis_anzahl(g['basis'], liste) - 1, 0, -1))
        # Linie 0 der Vorlage kann mehr Zutaten oder Ausgaben haben als unsere: ueberzaehlige entfernen
        l0 = 'productionPoint/productions/production'
        w0 = ET.parse(g['basis'].replace('$data', DATA)).getroot().findall(l0)[0]
        for art in ('input', 'output'):
            n = len(w0.findall('%ss/%s' % (art, art)))
            a += ''.join('            <remove path=%s/>\n' % qa('placeable.%s(0).%ss.%s(%d)' % (l0.replace('/', '.'), art, art, i)) for i in range(n - 1, 0, -1))
        # alle eigenen Linien teilen sich den Takt: zwei laufen mit je der Haelfte
        a += setz('placeable.productionPoint.productions#sharedThroughputCapacity', 'true')
        sorten = []
        for l in linien:
            for f, _, _ in l['inputs'] + l['outputs']:
                if f not in sorten: sorten.append(f)
        for i, f in enumerate(sorten):
            q = 'placeable.productionPoint.storage.capacity(%d)' % i
            voll = max(lager(m, round(l['cycles'], 2), art) for l in alle for w, m, art in l['inputs'] + l['outputs'] if w == f)
            if g.get('ersatz'): voll = lager_ersatz(f, alle)
            a += setz(q + '#fillType', f) + setz(q + '#capacity', voll)
        # Vorlagen mit festen Palettenplaetzen (Brauerei): jeder Platz nimmt unsere Palettenwaren
        plaetze = ET.parse(g['basis'].replace('$data', DATA)).getroot().findall('productionPoint/palletSpawner/spawnPlaces/spawnPlace')
        aus = ' '.join(dict.fromkeys(f for l in linien for f, _, art in l['outputs'] if art == 'Palette'))
        a += ''.join(setz('placeable.productionPoint.palletSpawner.spawnPlaces.spawnPlace(%d)#fillTypes' % i, aus) for i, p in enumerate(plaetze) if p.get('fillTypes'))
    for p, w in g.get('setze', []): a += setz(p, w)
    for i, l in enumerate(linien):
        b = 'placeable.productionPoint.productions.production(%d)' % i
        a += setz(b + '#id', l['id']) + setz(b + '#name', '%s') + setz(b + '#params', text('hm_line_' + l['id'], '+ ' + l['de'], '+ ' + l['en'])) + setz(b + '#cyclesPerHour', zahl(l['cycles'])) + setz(b + '#costsPerActiveHour', zahl(l['costs']))
        for art in ('inputs', 'outputs'):
            for j, (f, m, _) in enumerate(l[art]):
                q = '%s.%s.%s(%d)' % (b, art, art[:-1], j); a += setz(q + '#fillType', f) + setz(q + '#amount', zahl(m))
    schreibe('placeables/%s.xml' % k, KOPF + '<placeable type=%s>\n    <parentFile xmlFilename=%s>\n        <attributes>\n%s        </attributes>\n    </parentFile>\n    <storeData>\n        <name>%s</name>\n        <functions>\n            <function>%s</function>\n        </functions>\n        <image>%s</image>\n        <price>%s</price>\n        <showInStore>true</showInStore>\n        <canBeSold>true</canBeSold>\n        <lifetime>1000</lifetime>\n        <rotation>0</rotation>\n        <brand>%s</brand>\n        <species>PLACEABLE</species>\n        <category>%s</category>\n        <brush>\n            <type>placeable</type>\n            <category>production</category>\n            <tab>%s</tab>\n        </brush>\n%s    </storeData>\n</placeable>\n'
        % (qa(g['typ']), qa(g['basis']), a, name, fkt, bild, g['preis'], S.get('marke', 'NONE'), g['kategorie'], g['reiter'], SPEICHER))

ft = ''
for f in S['sorten']:
    n = f['name']; t = text('hm_fillType_' + n[3:].lower(), f['de'], f['en'])
    fak = ''.join('                    <factor period="%d" value="%s"/>\n' % (i + 1, v) for i, v in enumerate(f.get('monate', [1] * 12)))
    ft += '        <fillType name="%s" title="%s" showOnPriceTable="true" isPalletType="true">\n            <physics massPerLiter="%s" maxPhysicalSurfaceAngle="38"/>\n            <economy pricePerLiter="%s">\n                <factors>\n%s                </factors>\n            </economy>\n            <image hud="%s"/>\n            <pallet filename="pallets/%s.xml"/>\n        </fillType>\n' % (n, t, f['masse'], f['preis'], fak, f['hud'], n[3:].lower())
    b = 'vehicle.fillUnit.fillUnitConfigurations.fillUnitConfiguration(0).fillUnits.fillUnit'
    a = setz('vehicle.storeData.name', t) + setz('vehicle.storeData.showInStore', 'false') + setz(b + '#fillTypes', n) + setz(b + '#startFillType', n) + setz(b + '#capacity', 1000)
    schreibe('pallets/%s.xml' % n[3:].lower(), KOPF + '<vehicle type="pallet">\n    <parentFile xmlFilename=%s>\n        <attributes>\n%s        </attributes>\n    </parentFile>\n    <storeData>\n        <name>%s</name>\n        <image>%s</image>\n        <brand>NONE</brand>\n        <category>pallets</category>\n%s    </storeData>\n</vehicle>\n' % (qa(f['palette']), a, t, bild_der_palette(f['palette']), SPEICHER))
kat = {}
for f in S['sorten']:
    for k in f['kategorie'].split(): kat.setdefault(k, []).append(f['name'])
schreibe('fillTypes.xml', KOPF + '<map>\n    <fillTypes>\n' + ft + '    </fillTypes>\n    <fillTypeCategories>\n' + ''.join('        <fillTypeCategory name="%s">%s</fillTypeCategory>\n' % (k, ' '.join(v)) for k, v in sorted(kat.items())) + '    </fillTypeCategories>\n</map>\n')
for sp in ('de', 'en'):
    schreibe('l10n/translation_%s.xml' % sp, KOPF + '<l10n>\n    <texts>\n' + ''.join('        <text name=%s text=%s/>\n' % (qa(k), qa(v)) for k, v in sorted(texte[sp].items())) + '    </texts>\n</l10n>\n')
t = S['mod']
schreibe('modDesc.xml', KOPF + '<modDesc descVersion="114">\n    <author>FS25_ServerRules contributors</author>\n    <version>%s</version>\n    <title>\n        <en>%s</en>\n        <de>%s</de>\n    </title>\n    <description>\n        <en><![CDATA[%s]]></en>\n        <de><![CDATA[%s]]></de>\n    </description>\n    <iconFilename>icon_hofmarke.dds</iconFilename>\n    <multiplayer supported="true"/>\n    <l10n filenamePrefix="l10n/translation"/>\n%s    <fillTypes filename="fillTypes.xml"/>\n    <storeItems>\n%s    </storeItems>\n</modDesc>\n'
    % (t['version'], es(t['en']), es(t['de']), t['en_text'], t['de_text'], '    <dependencies>\n' + ''.join('        <dependency>%s</dependency>\n' % d for d in t['braucht']) + '    </dependencies>\n' if t.get('braucht') else '', ''.join('        <storeItem xmlFilename="placeables/%s.xml"/>\n' % g['id'] for g in S['gebaeude']) + ''.join('        <storeItem xmlFilename="pallets/%s.xml"/>\n' % f['name'][3:].lower() for f in S['sorten'])))
print('%d Gebaeude, %d Linien, %d Sorten, %d Texte' % (len(S['gebaeude']), sum(len(linien_von(g)[0]) for g in S['gebaeude']), len(S['sorten']), len(texte['de'])))
