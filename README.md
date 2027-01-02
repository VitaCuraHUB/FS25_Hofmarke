# FS25_Hofmarke – Farm Brand (Farming Simulator 25)

Eight small farm buildings that turn what you grow, milk, shear, saw and dig into goods with a name of their own.
Nothing is a must, nothing runs out: build what you feel like.

> Status: test version. Back up your savegame. Without this mod its buildings and goods disappear from a savegame.

| Building | Price | What it does |
|---|---|---|
| Packing room | 30,000 | packs several farm goods into gift baskets and boxes |
| Weaving room | 40,000 | blankets, knitwear, cloth and rope from wool, cotton and straw |
| Garden kitchen | 42,000 | salads, soups and meals from vegetables |
| Feed kitchen | 42,000 | feed and seeds from your own grain, loose or on pallets |
| Farm kitchen | 45,000 | bread, cakes and snacks; a hand mill makes the first flour |
| Cellar | 45,000 | ripens cheese, smokes fish, makes farm wine |
| Farm shop | 60,000 | sells your goods, special ones for a bit more |
| Brewery and distillery | 95,000 | malt, beer and spirits from grain, potatoes, beets and fruit |

14 new goods come on pallets: farm basket, honey cake, wool blanket, cellar cheese, farm snack board, fresh whey, brewing
malt, farm beer, farm spirit, farm wine, smoked fish, wooden crate, wooden toys and fuel pellets.

Since 1.2.0 there are eight more production buildings with base-game goods (at most 11 recipes each):

| Building | Price | What it does |
|---|---|---|
| Baustoffproduktion (klein) – building materials | 72,000 | cement, bricks, roof plates from stone; beams and prefab walls from wood goods |
| Milchprodukte-Produktion – dairy | 62,000 | butter, cheese, mozzarella, chocolate, bottled milk |
| Holzwarenproduktion – wood products | 59,000 | boards, planks, beams, furniture, barrels, buckets, bathtubs, carton and paper |
| Wollprodukte-Produktion (mittel) – wool products | 78,000 | fabric, rope, clothes |
| Nahrungsmittelproduktion – food | 83,000 | preserves, juice, raisins, soups, rice rolls, crisps, cereal |
| Hofprodukteproduktion (klein) – farm supplies | 115,000 | fertilizer, liquid fertilizer, lime, mineral feed, seeds |
| Bäckerei mit Mühle – bakery with mill | 62,000 | flour, bread, strawberry cake |
| Ölmühle (klein) – oil mill | 59,000 | sunflower, canola, olive and rice oil |

- Recipes of one building share its time: one recipe runs at full speed, two at half speed each.
- Works on a dedicated server and in single player. All players need the same version.
- Needs [FS25_ServerRules](https://github.com/VitaCuraHUB/FS25_ServerRules): it adds the recipes that use goods of other
  mods, an extra tab in the build menu and a search "what can I make of this, and where?".
- [FS25_Auftragsketten](https://github.com/VitaCuraHUB/FS25_Auftragsketten) has customers for these goods.

## For builders

- The buildings and pallets use the models of the base game through `parentFile`. There are no game files in this repository.
- `config/hofmarke.json` describes the buildings (base model, price, what they accept) and the goods, `config/rezepte.json`
  the recipes (`config/rezepte-ersatz.json` holds those of the eight buildings added in 1.2.0 and is edited by hand). `tools/baue.py` writes the building, pallet, fill type and text files from both.
- Build and test: `powershell -ExecutionPolicy Bypass -File tools\build.ps1` (runs `tests/pruefe.py`; needs the installed
  game for the base models).
- Ids, file names and names of goods never change once released: savegames refer to them.

MIT License, see `LICENSE`.
