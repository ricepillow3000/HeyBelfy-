import sys
from pathlib import Path

INK = {
    "k": "#141C33",
    "w": "#FFFFFF",
    "b": "#2FA8E8",
    "l": "#8FDCFF",
    "d": "#1C5FB8",
    "g": "#9AA0AC",
    "p": "#FFA9BF",
    "y": "#FFD766",
    "r": "#C2413B",
    "v": "#7F8FE0",
    "s": "#D5D9E2",
    "o": "#8A6A2F",
    "K": "#000000",
    "R": "#EE3D1F",
    "G": "#76F23A",
    "B": "#0049F8",
    "Y": "#FFF843",
}
ART = {
    "start": """
................
.......KKKK.....
K.....KKKKKKK..K
..K.KKKKRRKKKKKK
K.KKKKKKRRKKGGKK
R.....KRRKKKGGKK
..R.RRKRKKKGGKKK
R.RRRRKKKKKGKKKK
B.....KKBBKKKKKK
..B.BBKKBBKKYYKK
B.BBBBKBBKKKYYKK
K.....KBKKKYYKKK
..K.KKKKKKKYKKKK
K.KKKKK...KKKKKK
...........KK..K
................""",
    "globe": """
...........dddd.
....bbbbbbb..dd.
...bblllbbbbb.d.
..bllllbbbbbbbd.
.bblllbbbllbbdd.
.bllbbbblllldbb.
.blbbbbbllldlbb.
.bbbbbbbbdddlbb.
.bbblbbbddbbbbb.
.bbllbddbbbblbb.
.dblddbbbbbllbb.
d.ddbbbbbbblbb..
d.bbbblllbbbb...
dd..bbbbbbbb....
.dddd...........
................""",
    "mail": """
...bbbbb........
..blllbbb.......
.bllbbbblb......
.blbbbbllb......
.bbbllbblb......
.bbblllbbb......
..bbblbbkkkkkkk.
...bbbbkwwwwwppk
.......kswwwwppk
.......kwswwwswk
.......kwwswswwk
.......kwwwswwwk
.......kwwwwwwwk
.......kkkkkkkkk
................
................""",
    "notes": """
.............rr.
............ypr.
.llllllllllyyyk.
.llwwwwwwwyyyok.
.lwwwwwwwyyyowk.
.wwwwwwwyyyowwk.
.wwwwwwyyyowwwk.
.wwwwwyyyowwwwk.
.wgwwwkyowwwwwk.
.wwgwkkwwwwwwwk.
.wwwggwwwwwwwlk.
.wwwwwwwwwwwllk.
.lwwwwwwwwwlllk.
.llllllllllllbk.
.kkkkkkkkkkkkkk.
................""",
    "dish": """
.dd........g....
.ddd.......kg...
...bb......kg...
..blkb......kg..
.bllbkb.....kg..
.blbbbkb....kg..
.blbbbbb....kg..
.bbbbbbb....kg..
..bbbbb....kg...
...bbb....kg....
....kk...kg.....
.....kkkkg......
......yk........
....yyyyyy......
....kkkkkkk.....
................""",
    "calendar": """
.k..k..k..k.....
dddddddddddd....
dldldldldldd....
dddddddddddd....
kwwwwwwwwwwk....
kwswswswswwk....
kwwwwwwrrrrr....
kwswswrrwwwrr...
kwwwwrrwwkwwrr..
kwswsrwwwkwwwr..
kwwwwrwwwkkkwr..
kwswsrwwwwwwwr..
kkkkkrrwwwwwrr..
......rrwwwrr...
.......rrrrr....
................""",
}
for n, a in ART.items():
    rows = a.strip("\n").split("\n")
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (n, len(rows), [len(r) for r in rows])
    by = {}
    for y, r in enumerate(rows):
        x = 0
        while x < 16:
            e = x
            while e < 16 and r[e] == r[x]:
                e += 1
            if r[x] != ".":
                by.setdefault(r[x], []).append(f"M{x} {y}h{e - x}v1h-{e - x}z")
            x = e
    Path(sys.argv[1], f"bar-{n}.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges">'
        + "".join(f'<path fill="{INK[c]}" d="{"".join(d)}"/>' for c, d in by.items())
        + "</svg>\n",
        newline="\n",
    )
