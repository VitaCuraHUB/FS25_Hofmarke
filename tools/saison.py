# saison.py: schreibt die Saisonkurven der 14 Waren (Maerz bis Februar) nach config/hofmarke.json
# Rohwerte je Monat; die Summe wird auf JAHR gebracht, der Jahresdurchschnitt bleibt damit wie in 1.0.0 (Aufruf: python tools/saison.py)
import json, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config', 'hofmarke.json')
#                  Mrz   Apr   Mai   Jun   Jul   Aug   Sep   Okt   Nov   Dez   Jan   Feb
ROH = dict(
    FARMBASKET  = (1.02, 1.08, 0.98, 0.93, 0.90, 0.90, 0.95, 1.00, 1.06, 1.22, 0.98, 0.98),   # Ostern und Weihnachten
    HONEYCAKE   = (0.98, 0.95, 0.91, 0.88, 0.87, 0.89, 0.97, 1.05, 1.14, 1.22, 1.08, 1.04),   # Weihnachtszeit
    WOOLBLANKET = (1.00, 0.93, 0.87, 0.83, 0.82, 0.86, 0.98, 1.08, 1.14, 1.20, 1.17, 1.12),   # kalte Monate
    CELLARCHEESE= (1.02, 0.98, 0.94, 0.90, 0.90, 0.93, 1.00, 1.05, 1.08, 1.12, 1.06, 1.02),   # Winter
    FARMSNACK   = (0.98, 1.02, 1.06, 1.09, 1.08, 1.06, 1.02, 0.97, 0.93, 0.95, 0.91, 0.93),   # Ausflugszeit
    FRESHWHEY   = (1.06, 1.01, 0.96, 0.90, 0.95, 0.95, 1.03, 1.09, 0.98, 0.96, 1.08, 1.07),   # wie Milch im Grundspiel
    MALT        = (1.04, 1.06, 1.03, 0.98, 0.89, 0.85, 0.88, 0.96, 1.03, 1.08, 1.12, 1.08),   # wie Gerste, etwas flacher
    FARMBEER    = (0.95, 1.00, 1.06, 1.13, 1.16, 1.14, 1.08, 1.02, 0.94, 0.95, 0.90, 0.91),   # Sommer
    SPIRIT      = (0.97, 0.95, 0.93, 0.92, 0.92, 0.93, 0.97, 1.04, 1.10, 1.20, 1.11, 1.06),   # Winter
    WINE        = (0.98, 1.00, 1.01, 0.96, 0.94, 0.95, 1.00, 1.05, 1.08, 1.17, 1.00, 0.96),   # Feiertage
    SMOKEDFISH  = (1.12, 1.15, 0.98, 0.93, 0.92, 0.94, 0.96, 0.98, 1.00, 1.12, 0.96, 1.00),   # Fastenzeit, Ostern, Weihnachten
    CRATE       = (0.90, 0.93, 0.98, 1.03, 1.08, 1.12, 1.14, 1.10, 0.99, 0.95, 0.88, 0.90),   # Erntezeit
    WOODTOY     = (0.94, 0.98, 0.95, 0.93, 0.92, 0.93, 0.96, 1.01, 1.12, 1.25, 1.04, 0.97),   # Weihnachten
    PELLETS     = (1.08, 0.94, 0.82, 0.76, 0.74, 0.78, 0.90, 1.06, 1.18, 1.26, 1.28, 1.20))   # Heizzeit
JAHR = dict(FARMBASKET=12.08, FARMBEER=12.24, SPIRIT=12.10, WINE=12.10, PELLETS=12.60)       # sonst 12
cfg = json.load(open(P, encoding='utf8'))
for s in cfg['sorten']:
    n = s['name'][3:]; roh = ROH[n]; ziel = round(JAHR.get(n, 12) * 100)
    genau = [v * ziel / sum(roh) for v in roh]; v = [int(x) for x in genau]
    for i in sorted(range(12), key=lambda i: genau[i] - v[i], reverse=True)[:ziel - sum(v)]: v[i] += 1
    assert sum(v) == ziel and len(v) == 12
    s['monate'] = [x / 100 for x in v]
    print(s['de'].ljust(15), ' '.join('%.2f' % x for x in s['monate']), '| Mittel %.3f' % (sum(s['monate']) / 12))
cfg['mod']['version'] = '1.1.0.0'
json.dump(cfg, open(P, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1); open(P, 'a', encoding='utf8', newline='\n').write('\n')
