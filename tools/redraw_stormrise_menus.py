#!/usr/bin/env python3
"""Draw StormRise menus at the native size of their BMenu font layers."""

import argparse
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "assets/stormrise/textures/gui"
CREAM = "#FFF3DC"
INK = "#272336"

# Material ramps run from selective outline to a warm specular highlight.
MATERIALS = {
    "gold": ("#593249", "#9E4A36", "#CF7231", "#F8B743", "#FFDC75", "#FFF1B3"),
    "ice": ("#243753", "#385B80", "#3B8EBA", "#66BCD8", "#A2DEE9", "#DDF8ED"),
    "leaf": ("#1C3B43", "#245951", "#27825D", "#45B46B", "#82D578", "#CDEDA4"),
    "wood": ("#412939", "#663B3F", "#8F5140", "#BF794A", "#DEA464", "#F2C88C"),
    "ruby": ("#542D49", "#853348", "#BB424C", "#E66358", "#F28A6D", "#FFD2A0"),
    "violet": ("#30294D", "#51416D", "#7954A1", "#A578CB", "#CA9BDE", "#F1D2E5"),
    "steel": ("#303248", "#4A526B", "#6F7892", "#98A9BD", "#BDC9D1", "#EDEDDC"),
    "paper": ("#694754", "#90605E", "#BA896E", "#D9AF85", "#F1D29E", "#FFF3DC"),
}

# Outline, shadow, local color, half-light, light, and selective rim.
BOARDS = {
    "pine": ("#20434A", "#265D55", "#327B60", "#469766", "#6BB37A", "#A1CA8E"),
    "berry": ("#582A4A", "#792F57", "#A03C69", "#BE527A", "#D77392", "#F5A69F"),
    "blue": ("#2C3B62", "#365581", "#436DA2", "#5987BA", "#76A5D2", "#AED0DB"),
    "copper": ("#603537", "#824533", "#A35838", "#C17649", "#D99763", "#EFC285"),
    "teal": ("#234A59", "#2C6579", "#327E91", "#489DB1", "#66BBC4", "#A4D9DA"),
    "violet": ("#49335E", "#613C87", "#7A4BA6", "#9766BC", "#AE88CB", "#DEB6DE"),
    "amber": ("#624137", "#895D32", "#A97838", "#C69644", "#DFB45F", "#F5D589"),
    "red": ("#5A2E48", "#863B4B", "#A94852", "#C65B5A", "#E4806D", "#F7B694"),
}
COUNTER = ("#362638", "#754540", "#BE8557", "#E1AC73")

# Insets for successive scanlines, with separate curves for each end of the card.
CHAMFER = ((4, 2, 1, 1, 0), (1, 1, 0))
ROUND = ((3, 1, 1, 0), (1, 1, 0))
LEAN = ((5, 3, 2, 1, 0), (2, 1, 0))
ARCH = ((3, 2, 1, 0), (3, 2, 1, 0))
FACE_SHAPES = {
    "pine": (ROUND, CHAMFER), "berry": (ROUND, ARCH), "blue": (CHAMFER, ROUND),
    "copper": (LEAN, CHAMFER), "teal": (CHAMFER, ARCH), "violet": (ARCH, ROUND),
    "amber": (LEAN, ROUND), "red": (ARCH, CHAMFER),
}
LIGHT_SPREAD = {
    "pine": 1, "berry": 3, "blue": -2, "copper": -4,
    "teal": 4, "violet": 1, "amber": -3, "red": -1,
}

# Boundaries of four broad color clusters, on the 52 px card grid.
# Each tuple ends the highlight, half-light and local color for that row.
LIGHT_STEPS = (
    (25, 39, 49), (25, 39, 49), (24, 38, 48), (22, 36, 46),
    (19, 34, 44), (16, 31, 42), (14, 28, 39), (12, 26, 37),
    (9, 23, 35), (7, 21, 33), (6, 18, 30), (5, 16, 28),
    (3, 15, 26), (3, 12, 24), (3, 10, 22), (3, 10, 22),
)

# Pixel clusters are drawn directly. A–F select a second material ramp.
SPRITES = {
    "gem": ("ice", "ice", """
        ...a444a...
        ..a45533a..
        .a5443332a.
        a443332222a
        .b4333221a.
        ..b33221a..
        ...b321a...
        ....b1a....
        .....a.....
    """),
    "crate": ("violet", "gold", """
        ...a4444a..
        ..a433333a.
        .a43333332a
        a444444332a
        a322233331a
        a32DD23321a
        a22CC22221a
        a222222221a
        a333333221a
        .aaaaaaaaa.
    """),
    "emerald": ("leaf", "leaf", """
        ....a444a..
        ...a45532a.
        ..a4533322a
        .a44333221a
        a444332211a
        a33332211a.
        .a332211a..
        ..a2211a...
        ...a11a....
        ....aa.....
    """),
    "shield": ("ice", "gold", """
        .a4444444a.
        a443333322a
        a43D333322a
        a4DDEC3321a
        a433C33321a
        b333C32221a
        .b3322221a.
        ..b32221a..
        ...b221a...
        ....baa....
    """),
    "gavel": ("wood", "gold", """
        .....a44a..
        ....a4433a.
        ...a433321a
        ...b33321a.
        ....b221a..
        ....a32a...
        ...a32a....
        ..a32a.....
        .a32a......
        .aaaaDDDDa.
        ...a222221a
    """),
    "scroll": ("paper", "ruby", """
        .b4444443a.
        a433333332a
        .a5444432a.
        .a54bba32a.
        .a5444332a.
        .a54ba332a.
        .a5442332a.
        .a543DE32a.
        a4333CC332a
        .a222222aa.
    """),
    "beacon": ("ice", "steel", """
        .....a.....
        ....a5a....
        ....a4a....
        ...a454a...
        ..a45532a..
        ..a44321a..
        ..a33221a..
        .ADDDDCCCA.
        ADDCCCCCCBA
        ABBCCCCBBBA
        .AAAAAAAAA.
    """),
    "swords": ("steel", "gold", """
        a44a...a55a
        a432a.a544a
        .a432a544a.
        ..a43443a..
        ...a443a...
        ..a44322a..
        .Da43a22CD.
        .DD3a.a2CC.
        a2CD...CC2a
        .aa.....aa.
    """),
    "pick": ("ice", "wood", """
        ...a4444a..
        .aa455332a.
        a44332a321a
        .aa..Daa21a
        ....DCA.a1a
        ...DCB...a.
        ..DCB......
        .DCB.......
        DCB........
        AB.........
    """),
    "ingot": ("gold", "gold", """
        ...a44444a.
        ..a4554432a
        .a44333321a
        a443333321a
        a333333321a
        a222222211a
        .aaaaaaaaa.
    """),
    "clover": ("leaf", "leaf", """
        .a44a.a44a.
        a4543a4532a
        a443333322a
        .a3333332a.
        a433333322a
        a433322221a
        .a22a2a11a.
        ....a2a....
        ...a2a.....
        ..aa.......
    """),
    "bench": ("wood", "paper", """
        ...a4444a..
        ..a4D4D32a.
        .a4D4D4322a
        a4D4D44321a
        a333333321a
        a32a33a221a
        a32a33a221a
        a22a22a211a
        a21a..a211a
        .aa....aaa.
    """),
    "pouch": ("wood", "gold", """
        ..a443332a.
        ...a4332a..
        ....DDD....
        ...a3432a..
        ..a443322a.
        .a443D3221a
        .a433C3221a
        .a333C2211a
        ..a22211aa.
        ...aaaaaa..
    """),
    "gift": ("ruby", "gold", """
        ...DD.CC...
        ..DEC.CBC..
        ...DDCCC...
        .a44DC333a.
        a444DC3322a
        a333DC3321a
        .a33DC221a.
        .a32DC221a.
        .a22DC211a.
        ..aaaaaaa..
    """),
    "tag": ("paper", "wood", """
        ......a44a.
        ....aa4332a
        ..aa443A32a
        .a45433321a
        a453CC321a.
        a43C3321a..
        a433321a...
        .a3321a....
        ..a21a.....
        ...aa......
    """),
    "compass": ("steel", "ruby", """
        ...a444a...
        ..a43332a..
        .a43aDaa2a.
        a43aDD1a21a
        a43aCC1a21a
        a33aC21a21a
        a32a421a11a
        .a32aaa11a.
        ..a22111a..
        ...aaaaa...
    """),
    "book": ("violet", "paper", """
        ..a444444a.
        .a44333332a
        a4432CCC21a
        a432CCBC21a
        a432CCC221a
        a432222221a
        a333333321a
        aDDEDDDDB1a
        .aCCCCCCaa.
        ..aaaaaaa..
    """),
    "flask": ("ice", "ruby", """
        ...a444a...
        ...a333a...
        ....a4a....
        ....a4a....
        ...a434a...
        ..a43DC2a..
        .a43EDCC2a.
        a443DDCC21a
        a433CCC211a
        .aaaaaaaaa.
    """),
    "armor": ("ice", "steel", """
        .a44a.aa4a.
        a4542a4432a
        a443333322a
        a43aDDa221a
        .aaaCCaaaa.
        ...aCC1a...
        ...a321a...
        ...a221a...
        ...aaaaa...
    """),
    "apple": ("ruby", "leaf", """
        .....aDDD..
        ....aDCCa..
        ..a44a3a...
        .a4544332a.
        a454433322a
        a443333321a
        a433332221a
        .a3332221a.
        ..a22a11a..
        ...aa.aa...
    """),
    "arrow": ("wood", "steel", """
        .......ADDA
        .......ADEA
        ......ADCCA
        .....aDCCA.
        ....a3AA...
        ...a3a.....
        ..a3a......
        .CDa.......
        CCBCC......
        ABBA.......
    """),
    "shard": ("violet", "violet", """
        .....a.....
        ....a5a....
        ....a54a...
        ...a4542a..
        ..a443322a.
        .a44333221a
        a44333221a.
        .a333221a..
        ..a3221a...
        ...a11a....
        ....aa.....
    """),
    "cage": ("steel", "gold", """
        ...a44444a.
        ..a4333332a
        .a44444432a
        a444444432a
        a4a3a3a32aa
        a3a3Ca221aa
        a3a3D3221aa
        a3a3a2a21aa
        a22222221aa
        .aaaaaaaaa.
    """),
    "furnace": ("steel", "gold", """
        ...a44444a.
        ..a4333332a
        .a43333321a
        a444444321a
        a43aaaa321a
        a43a22a321a
        a33aDCa221a
        a33DECC221a
        a222222211a
        .aaaaaaaaa.
    """),
    "orb": ("violet", "violet", """
        ...a444a...
        ..a55443a..
        .a5544332a.
        a444333322a
        a443333222a
        a433332221a
        a333322211a
        .a3322111a.
        ..a22111a..
        ...aaaaa...
    """),
    "frost": ("ice", "ice", """
        ....a5a....
        ...a554a...
        ..a45432a..
        .a4543322a.
        a454433221a
        a443332211a
        .a3332211a.
        ..a32211a..
        ...a111a...
        ....aaa....
    """),
    "crown": ("gold", "ruby", """
        a4...a5a...4a
        a54..a54..43a
        a544a443a432a
        a44444333332a
        a43D33D33D32a
        a33C22C22C21a
        .a444433332a.
        .a222222211a.
        ..aaaaaaaaa..
    """),
}

SPRITES.update({
    "boot": ("wood", "gold", """
        ..a444a....
        ..a33Ca....
        ..a22Da....
        ..a33Ca....
        ..a332a....
        ..a432a....
        ..a4322aaa.
        ..a4433221a
        .a33332221a
        .a22211111a
        ..aaaaaaaa.
    """),
    "spyglass": ("gold", "ice", """
        .......a44a
        ......a4EDa
        .....a43DCa
        ....a332aa.
        ...a3322a..
        ..a3322a...
        .a3322a....
        a4432a.....
        a332a......
        .aaa.......
    """),
    "scepter": ("gold", "ruby", """
        ......a44a.
        .....a4EDCa
        .....a4DC2a
        ......a33a.
        .....a43a..
        ....a43a...
        ...a43a....
        ..a43a.....
        .a43a......
        .a2a.......
        ..a........
    """),
    "star": ("gold", "gold", """
        .....a.....
        ....a5a....
        ....a4a....
        .aaa443aaa.
        a444433322a
        .a4333321a.
        ..a33321a..
        ..a33221a..
        .a32aaa21a.
        .aaa...aaa.
    """),
    "hammer": ("steel", "wood", """
        ..a4444a...
        .a455433a..
        a44333332a.
        a33222221a.
        .a222221aa.
        ....DCB....
        ...DCB.....
        ..DCB......
        .DCB.......
        .CB........
    """),
    "banner": ("ice", "gold", """
        .ECCCDB....
        .B.aaaaaaa.
        .B.a44332a.
        .B.a44D32a.
        .B.a4DCC2a.
        .B.a33321a.
        .B.a33221a.
        .B.a21a11a.
        .B.aa..aaa.
        .A.........
    """),
    "key": ("gold", "violet", """
        ...a444a...
        ..a45332a..
        ..a43AA2a..
        ..a43AA2a..
        ...a321a...
        ....a3a....
        ....a3aaa..
        ....a332a..
        ....a3aa...
        ....a32a...
        .....aa....
    """),
    "snowflake": ("ice", "ice", """
        ....a5a....
        .a...4...a.
        .a4..4..4a.
        ..a4.4.3a..
        ....454....
        a444454333a
        ....434....
        ..a4.3.2a..
        .a4..3..2a.
        .a...3...a.
        ....a3a....
    """),
    "ember_blade": ("ruby", "steel", """
        ........a5a
        .......a44a
        ......a443a
        .....a443a.
        ....a443a..
        ...a443a...
        ..a433a....
        .BD32a.....
        .BCD.......
        ABBCB......
        .AA........
    """),
    "rabbit": ("paper", "ruby", """
        ..a4a.a4a..
        ..aDC.aDC..
        ..aD3.aD3..
        ..a43.a43..
        ..a443333a.
        .a45333322a
        .a43a33a21a
        .a433D3221a
        .a3322221a.
        ..aaaaaaa..
    """),
    "lockbox": ("violet", "gold", """
        ...a44444a.
        ..a4554332a
        .a44333321a
        a444444321a
        a432DD2321a
        a432DC2321a
        a322CC2221a
        a333333321a
        a222222211a
        .aaaaaaaaa.
    """),
    "backpack": ("wood", "steel", """
        ...ACCCA...
        ...A...A...
        ..a44444a..
        .a4554332a.
        .a3333332a.
        .a4aDDa32a.
        .a43CC322a.
        .a4333221a.
        .a3333221a.
        .a2222211a.
        ..aaaaaaa..
    """),
    "small_gift": ("gold", "ruby", """
        ..CD.DC..
        ..CDCDC..
        a444C333a
        a333C322a
        a222C221a
        a333C221a
        a222C211a
        aaaaaaaaa
    """),
})

# Stems sit on the same baseline. Ascenders become taller, and р/у/д
# have space below the baseline instead of being squeezed into capitals.
TYPE = {
    "R": "0:###.|#..#|#..#|###.|#.#.|#..#|#..#",
    "a": "2:.##.|...#|.###|#..#|.###",
    "b": "0:#...|#...|###.|#..#|#..#|#..#|###.",
    "i": "0:#|.|#|#|#|#|#",
    "t": "0:.#.|.#.|###|.#.|.#.|.#.|..#",
    "P": "0:###.|#..#|#..#|###.|#...|#...|#...",
    "v": "2:#...#|#...#|.#.#.|.#.#.|..#..",
    "0": "0:.##.|#..#|#..#|#..#|#..#|#..#|.##.",
    "1": "0:.#.|##.|.#.|.#.|.#.|.#.|###",
    "2": "0:.##.|#..#|...#|..#.|.#..|#...|####",
    "3": "0:###.|...#|...#|.##.|...#|...#|###.",
    "4": "0:#..#|#..#|#..#|####|...#|...#|...#",
    "5": "0:####|#...|#...|###.|...#|...#|###.",
    "6": "0:.###|#...|#...|###.|#..#|#..#|.##.",
    "7": "0:####|...#|..#.|..#.|.#..|.#..|.#..",
    "8": "0:.##.|#..#|#..#|.##.|#..#|#..#|.##.",
    "9": "0:.##.|#..#|#..#|.###|...#|...#|###.",
    "-": "4:###",
    ".": "6:#",
    "#": "1:.#.#.|#####|.#.#.|.#.#.|#####|.#.#.",
    "₽": "0:.###.|.#..#|.###.|.#...|####.|.#...|.#...",
    "А": "0:.##.|#..#|#..#|#..#|####|#..#|#..#",
    "Б": "0:###.|#...|#...|###.|#..#|#..#|###.",
    "В": "0:###.|#..#|#..#|###.|#..#|#..#|###.",
    "Г": "0:####|#...|#...|#...|#...|#...|#...",
    "Д": "0:..##.|..#.#|..#.#|.#..#|.#..#|#####|#...#|#...#",
    "Е": "0:####|#...|#...|###.|#...|#...|####",
    "З": "0:###.|...#|...#|.##.|...#|...#|###.",
    "И": "0:#..#|#..#|#..#|#.##|##.#|#..#|#..#",
    "К": "0:#..#|#.#.|##..|#...|##..|#.#.|#..#",
    "Л": "0:..##|.#.#|.#.#|.#.#|.#.#|.#.#|#..#",
    "М": "0:#...#|##.##|#.#.#|#...#|#...#|#...#|#...#",
    "Н": "0:#..#|#..#|#..#|####|#..#|#..#|#..#",
    "О": "0:.##.|#..#|#..#|#..#|#..#|#..#|.##.",
    "П": "0:####|#..#|#..#|#..#|#..#|#..#|#..#",
    "Р": "0:###.|#..#|#..#|###.|#...|#...|#...",
    "С": "0:.###|#...|#...|#...|#...|#...|.###",
    "Т": "0:#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "Х": "0:#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "У": "0:#..#|#..#|#..#|.###|...#|..#.|##..",
    "Ч": "0:#..#|#..#|#..#|.###|...#|...#|...#",
    "Ш": "0:#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#####",
    "а": "2:.##.|...#|.###|#..#|.###",
    "б": "0:..##|##..|#...|###.|#..#|#..#|.##.",
    "в": "2:##.|#.#|##.|#.#|##.",
    "г": "2:###|#..|#..|#..|#..",
    "д": "2:..##.|..#.#|.#..#|.#..#|#####|#...#",
    "е": "2:.#.|#.#|###|#..|.##",
    "ё": "0:#.#|...|.#.|#.#|###|#..|.##",
    "ж": "2:#.#.#|.###.|..#..|.###.|#.#.#",
    "з": "2:###.|...#|.##.|...#|###.",
    "и": "2:#..#|#..#|#.##|##.#|#..#",
    "й": "0:.##.|....|#..#|#..#|#.##|##.#|#..#",
    "к": "2:#..#|#.#.|##..|#.#.|#..#",
    "л": "2:..##|.#.#|.#.#|.#.#|#..#",
    "м": "2:#...#|##.##|#.#.#|#...#|#...#",
    "н": "2:#.#|#.#|###|#.#|#.#",
    "о": "2:.##.|#..#|#..#|#..#|.##.",
    "п": "2:###|#.#|#.#|#.#|#.#",
    "р": "2:##.|#.#|#.#|#.#|##.|#..|#..",
    "с": "2:.###|#...|#...|#...|.###",
    "т": "2:###|.#.|.#.|.#.|.#.",
    "у": "2:#..#|#..#|#..#|.###|...#|#..#|.##.",
    "ф": "0:..#..|..#..|.###.|#.#.#|#.#.#|.###.|..#..|..#..",
    "х": "2:#..#|#..#|.##.|#..#|#..#",
    "ц": "2:#..#.|#..#.|#..#.|#..#.|#####|....#",
    "ч": "2:#..#|#..#|.###|...#|...#",
    "ш": "2:#.#.#|#.#.#|#.#.#|#.#.#|#####",
    "щ": "2:#.#.#.|#.#.#.|#.#.#.|#.#.#.|######|.....#",
    "ы": "2:#...#|#...#|##..#|#.#.#|##..#",
    "ь": "2:#...|#...|###.|#..#|###.",
    "ъ": "2:##..|.#..|.##.|.#.#|.##.",
    "э": "2:###.|...#|.###|...#|###.",
    "ю": "2:#..#.|#.#.#|###.#|#.#.#|#..#.",
    "я": "2:.###|#..#|.###|.#.#|#..#",
}
NARROW_TYPE = {
    **TYPE,
    "Х": "0:#..#|#..#|.##.|.##.|#..#|#..#|#..#",
    "а": "2:##.|..#|.##|#.#|.##",
    "д": "2:.##.|.#.#|.#.#|.#.#|####|#..#",
    "л": "2:..#|.##|#.#|#.#|#.#",
    "м": "2:#..#|####|#..#|#..#|#..#",
    "о": "2:.#.|#.#|#.#|#.#|.#.",
    "ь": "2:#..|#..|##.|#.#|##.",
}

MAIN = {
    "donate_tile": ("Донат", "gem", "berry"), "kits_tile": ("Наборы", "crate", "violet"),
    "shop_tile": ("Магазин", "emerald", "pine"), "warps_tile": ("Варпы", "orb", "blue"),
    "clans": ("Кланы", "shield", "blue"), "ah": ("Аукцион", "gavel", "copper"),
    "quests": ("Задания", "scroll", "amber"), "events": ("События", "beacon", "violet"),
    "duels": ("Дуэли", "swords", "red"), "mine": ("Шахта", "pick", "blue"),
    "buyers": ("Скупка", "ingot", "copper"), "lottery": ("Лотерея", "clover", "pine"),
    "crafts": ("Рецепты", "bench", "copper"), "salary": ("Зарплата", "pouch", "amber"),
    "rtp": ("Телепорт", "compass", "teal"), "free": ("Награды", "gift", "red"),
    "titles": ("Стиль", "tag", "berry"), "help": ("Помощь", "book", "blue"),
}
HOME_FONT = "front"
SECTIONS_FONT = "all_sections"
HOME_KEYS = ("shop_tile", "kits_tile", "donate_tile", "titles", "free", "ah")
HOME = {key: MAIN[key] for key in HOME_KEYS}
HOME["titles"] = ("Дизайн", "tag", "blue")
HOME["more"] = ("Ещё разделы", "book", "blue")
SECTIONS = {key: card for key, card in MAIN.items() if key not in HOME}
CROWN = {
    "season": ("Сезонные предметы", "frost", "teal"),
    "potions": ("Зелья", "flask", "berry"), "weapons": ("Оружие", "swords", "red"),
    "armor": ("Броня", "armor", "blue"), "rashodniki": ("Запасы", "apple", "pine"),
    "arrows": ("Стрелы", "arrow", "amber"), "stormitems": ("Реликвии", "shard", "violet"),
    "spawners": ("Спавнеры", "cage", "teal"), "furnaces": ("Печи", "furnace", "copper"),
    "balls": ("Шары", "orb", "berry"), "instruments": ("Орудия", "pick", "pine"),
    "enchbooks": ("Чары", "book", "violet"), "premiumkits": ("Премиум", "crate", "amber"),
}
KITS = {
    "item-3": ("Странник", "boot", "copper"),
    "item-4": ("Хранитель", "shield", "pine"),
    "item-5": ("Искатель", "pick", "teal"),
    "item-6": ("Провидец", "spyglass", "blue"),
    "item-14": ("Архонт", "scepter", "copper"),
    "item-7": ("Астрал", "star", "violet"),
    "item-10": ("Титан", "hammer", "amber"),
    "item-11": ("Герцог", "banner", "blue"),
    "item-12": ("Князь", "key", "berry"),
    "item-13": ("Император", "crown", "red"),
    "item-15": ("Спонсор", "ingot", "violet"),
    "item-16": ("Винтер", "snowflake", "teal"),
    "item-1": ("Диабло", "ember_blade", "red"),
    "item-18": ("Rabbit", "rabbit", "pine"),
    "item-9": ("Плюс про", "lockbox", "berry"),
    "item-2": ("Старт", "backpack", "blue"),
    "item-17": ("ПВП", "swords", "copper"),
    "item-8": ("Плюс", "small_gift", "amber"),
}


def letters(label, alphabet=TYPE, tracking=1):
    points = []
    width = 0
    for char in label:
        if char == " ":
            width += 3 + (tracking - 1)
            continue
        top, glyph = alphabet[char].split(":")
        rows, offset = glyph.split("|"), int(top)
        for y, row in enumerate(rows):
            points.extend((width + x, y + offset) for x, pixel in enumerate(row) if pixel == "#")
        width += max(map(len, rows)) + tracking
    return width - tracking, points


def caption(draw, x, y, width, label, center=False, alphabet=TYPE, shadow=INK):
    text_width, points = letters(label, alphabet)
    if text_width > width and alphabet is TYPE:
        text_width, points = letters(label, NARROW_TYPE)
    assert text_width <= width, (label, text_width, width)
    left = x + ((width - text_width) // 2 if center else 0)
    ink = {(left + a, y + b) for a, b in points}
    draw.point(list({(a, b + 1) for a, b in ink} - ink), shadow)
    draw.point(list(ink), CREAM)


def put_sprite(draw, name, center, floor, dark):
    first, second, pixels = SPRITES[name]
    ramp = dict(zip("a12345ABCDEF", MATERIALS[first] + MATERIALS[second]))
    ramp["b"] = ramp["1"]
    rows = pixels.split()
    left = center - max(map(len, rows)) // 2
    top = floor - len(rows)
    # The shadow follows the footprint of the object on the top face of the counter.
    footprint = [x for row in rows[-2:] for x, pixel in enumerate(row) if pixel != "."]
    draw.line((left + min(footprint), floor, left + max(footprint) + 2, floor), dark)
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel != ".":
                draw.point((left + x, top + y), ramp[pixel])


def edge_insets(profile, height):
    top, bottom = profile
    return (*top, *(0,) * (height - len(top) - len(bottom)), *reversed(bottom))


def display_face(draw, x, y, width, height, board):
    outline, shadow, local, mid, light, rim = BOARDS[board]
    left_profile, right_profile = (edge_insets(profile, height) for profile in FACE_SHAPES[board])
    right = x + width - 1
    spread = LIGHT_SPREAD[board]
    for row, (left_inset, right_inset) in enumerate(zip(left_profile, right_profile)):
        yy = y + row
        draw.line((x + left_inset, yy, right - right_inset, yy), outline)
        if row in (0, height - 1):
            continue
        left_edge = x + max(left_inset + 1, left_profile[row - 1], left_profile[row + 1])
        right_edge = right - max(right_inset + 1, right_profile[row - 1], right_profile[row + 1])
        start = left_edge
        bands = tuple(end + spread for end in LIGHT_STEPS[row * 16 // height])
        for end, color in zip((*bands, 52), (light, mid, local, shadow)):
            stop = min(x + end * width // 52 - 1, right_edge)
            if stop >= start:
                draw.line((start, yy, stop, yy), color)
                start = stop + 1
        if row == 1:
            draw.line((left_edge, yy, min(left_edge + (width // 4), right_edge), yy), rim)
        elif row < 7:
            draw.point((left_edge, yy), rim)


def card(draw, x, y, width, label, icon, board):
    _, shadow, local, mid, light, rim = BOARDS[board]
    right, bottom = x + width - 1, y + 15
    display_face(draw, x, y, width, 16, board)
    if icon == "frost":
        floor = bottom - 2
        # Ice shelves pick their colors from the panel so the banner reads as one scene.
        draw.line((x + 4, floor, x + 29, floor), light, width=1)
        draw.line((x + 5, floor + 1, x + 26, floor + 1), mid)
        draw.line((right - 29, floor, right - 4, floor), mid)
        draw.line((right - 26, floor + 1, right - 5, floor + 1), local)
        draw.line((x + 7, floor, x + 11, floor), rim)
        put_sprite(draw, icon, x + 15, floor, COUNTER[0])
        put_sprite(draw, "crown", right - 16, floor, COUNTER[0])
        caption(draw, x + 28, y + 4, width - 56, label, center=True, shadow=BOARDS[board][0])
    else:
        floor = bottom - 2
        group_x = x
        if width > 52:
            text_width, _ = letters(label)
            group_x += (width - text_width - 14) // 2
        if board in ("copper", "amber", "red", "berry"):
            shelf = COUNTER[3], COUNTER[2], COUNTER[1]
        else:
            shelf = light, mid, local
        draw.line((group_x + 3, floor, group_x + 14, floor), shelf[1])
        draw.line((group_x + 4, floor + 1, group_x + 12, floor + 1), shelf[2])
        draw.line((group_x + 3, floor, group_x + 5, floor), shelf[0])
        put_sprite(draw, icon, group_x + 7, floor, shadow)
        caption(draw, group_x + 14, y + 4, right - group_x - 14, label, shadow=BOARDS[board][0])


def storefront(draw, x, y):
    outline, shade, local, light, edge, _ = MATERIALS["wood"]
    gold_outline, gold_shade, _, gold, gold_light, _ = MATERIALS["gold"]
    draw.line((x + 2, y + 29, x + 43, y + 29), "#265D55", width=2)
    draw.rectangle((x + 6, y + 7, x + 9, y + 28), fill=outline)
    draw.rectangle((x + 34, y + 7, x + 37, y + 28), fill=outline)
    draw.line((x + 7, y + 8, x + 7, y + 26), local)
    draw.line((x + 35, y + 8, x + 35, y + 26), shade)
    draw.rectangle((x + 8, y + 16, x + 35, y + 26), fill="#285E50")
    draw.rectangle((x + 9, y + 16, x + 34, y + 20), fill="#31735A")
    draw.polygon([(x + 4, y + 1), (x + 36, y + 1), (x + 42, y + 10),
                  (x + 42, y + 13), (x, y + 13), (x, y + 10)], fill=outline)
    draw.polygon([(x + 5, y + 2), (x + 35, y + 2), (x + 40, y + 10),
                  (x + 1, y + 10)], fill=gold)
    draw.polygon([(x + 11, y + 2), (x + 17, y + 2), (x + 16, y + 10),
                  (x + 8, y + 10)], fill="#C65B5A")
    draw.polygon([(x + 24, y + 2), (x + 30, y + 2), (x + 34, y + 10),
                  (x + 26, y + 10)], fill="#C65B5A")
    draw.line((x + 5, y + 2, x + 10, y + 2), gold_light)
    draw.line((x + 1, y + 11, x + 40, y + 11), gold_shade)
    for left, end in ((1, 7), (17, 25), (35, 40)):
        draw.line((x + left, y + 11, x + end, y + 11), gold)
    draw.rectangle((x + 4, y + 23, x + 39, y + 28), fill=outline)
    draw.rectangle((x + 5, y + 23, x + 38, y + 24), fill=light)
    draw.line((x + 6, y + 23, x + 16, y + 23), edge)
    draw.rectangle((x + 6, y + 25, x + 37, y + 26), fill=local)
    put_sprite(draw, "emerald", x + 16, y + 23, shade)
    put_sprite(draw, "ingot", x + 29, y + 23, gold_outline)


def kit_chest(draw, x, y):
    outline, shade, local, light, edge, highlight = MATERIALS["wood"]
    gold_outline, gold_shade, gold_local, gold, gold_light, _ = MATERIALS["gold"]
    draw.line((x + 1, y + 28, x + 43, y + 28), "#613C87", width=2)
    draw.polygon([(x + 2, y + 12), (x + 11, y + 4), (x + 33, y + 4),
                  (x + 42, y + 11), (x + 42, y + 22), (x + 36, y + 27),
                  (x + 3, y + 27)], fill=outline)
    draw.polygon([(x + 4, y + 12), (x + 12, y + 5), (x + 33, y + 5),
                  (x + 40, y + 11), (x + 33, y + 15), (x + 4, y + 15)], fill=light)
    draw.line((x + 13, y + 5, x + 29, y + 5), edge)
    draw.line((x + 12, y + 6, x + 21, y + 6), highlight)
    draw.rectangle((x + 4, y + 16, x + 33, y + 25), fill=local)
    draw.line((x + 5, y + 17, x + 29, y + 17), light)
    draw.line((x + 5, y + 24, x + 31, y + 24), shade)
    draw.polygon([(x + 34, y + 16), (x + 41, y + 12), (x + 41, y + 21),
                  (x + 35, y + 25), (x + 34, y + 25)], fill=shade)
    draw.line((x + 35, y + 16, x + 40, y + 13), local)
    for band in (8, 28):
        draw.line((x + band, y + 16, x + band, y + 24), gold_local, width=2)
        draw.line((x + band, y + 16, x + band, y + 18), gold)
    draw.rectangle((x + 17, y + 14, x + 23, y + 21), fill=gold_outline)
    draw.rectangle((x + 18, y + 15, x + 22, y + 20), fill=gold_shade)
    draw.line((x + 18, y + 15, x + 21, y + 15), gold_light)
    draw.rectangle((x + 19, y + 16, x + 21, y + 18), fill=gold)
    put_sprite(draw, "swords", x + 34, y + 12, shade)


def home_card(draw, x, y, width, height, label, icon, board):
    display_face(draw, x, y, width, height, board)
    if height == 52:
        if icon == "emerald":
            storefront(draw, x + width - 58, y + 6)
        else:
            kit_chest(draw, x + width - 55, y + 6)
        caption(draw, x + 8, y + height - 13, width - 16, label, shadow=BOARDS[board][0])
    else:
        assert height == 16
        text_width, _ = letters(label)
        group_x = x + ((width - text_width - 16) // 2 if width > 90 else 12)
        put_sprite(draw, icon, group_x + 6, y + 13, BOARDS[board][1])
        caption(draw, group_x + 16, y + 4, text_width, label, shadow=BOARDS[board][0])


def kit_card(draw, x, y, width, label, icon, board):
    display_face(draw, x, y, width, 16, board)
    _, shadow, local, mid, light, _ = BOARDS[board]
    draw.line((x + 3, y + 13, x + 12, y + 13), mid)
    draw.line((x + 3, y + 13, x + 5, y + 13), light)
    draw.line((x + 4, y + 14, x + 12, y + 14), local)
    put_sprite(draw, icon, x + 7, y + 13, shadow)
    text_left = 13 if width == 34 else 14
    available = width - text_left - 1
    text_width, _ = letters(label)
    alphabet = NARROW_TYPE if text_width > available else TYPE
    caption(draw, x + text_left, y + 4, available, label, alphabet=alphabet, shadow=BOARDS[board][0])


def draw_menu(config_root, relative, cards, *, texture_relative=None):
    config = (config_root / "menu" / f"{relative}.yml").read_text(encoding="utf-8")
    assert re.search(r"^size: 54$", config, re.M), relative
    slots = dict(re.findall(r"^  ([\w-]+):\n(?:    [^\n]*\n)*?    slot: '([\d,]+)'$", config, re.M))
    assert slots.keys() - {"back"} == cards.keys(), (relative, slots.keys() ^ cards.keys())
    texture = GUI / "slots" / f"{texture_relative or relative}.png"
    slots_layer = Image.new("RGBA", (176, 126))
    if "back" in slots:
        # Kits share the last row with cards; only the last two slots are the back plate.
        footer_row, back_col = divmod(int(slots["back"].split(",")[0]), 9)
        footer_y = 17 + 18 * footer_row
        footer_x = 7 + 18 * back_col if relative == "kits/main" else 0
        back_texture = texture if relative in ("shop/crown", "kits/main") else GUI / "slots/shop/crown.png"
        with Image.open(back_texture) as original:
            footer = original.convert("RGBA").crop((footer_x, footer_y, 176, 126))
        slots_layer.paste(footer, (footer_x, footer_y))
    draw = ImageDraw.Draw(slots_layer)
    occupied = set()
    for item, (label, icon, board) in cards.items():
        indices = list(map(int, slots[item].split(",")))
        coords = [divmod(index, 9) for index in indices]
        rows = sorted({row for row, _ in coords})
        columns = sorted({column for _, column in coords})
        row, column = rows[0], columns[0]
        assert coords == [(rr, cc) for rr in range(row, rows[-1] + 1)
                          for cc in range(column, columns[-1] + 1)]
        assert 0 <= row <= rows[-1] < 6
        assert not occupied.intersection(indices)
        occupied.update(indices)
        x, y = 8 + column * 18, 18 + row * 18
        width, height = len(columns) * 18 - 2, len(rows) * 18 - 2
        if texture_relative == f"main/{HOME_FONT}":
            home_card(draw, x, y, width, height, label, icon, board)
        else:
            assert height == 16
            painter = kit_card if relative == "kits/main" else card
            painter(draw, x, y, width, label, icon, board)
    # Font advance is measured from the rightmost opaque pixel, even for one-cell glyphs.
    assert slots_layer.getbbox()[2] == (169 if relative == "kits/main" else 168)
    slots_layer.save(texture, optimize=True)


def heading(image, label, alphabet=TYPE):
    draw = ImageDraw.Draw(image)
    for y in range(5, 17):
        draw.line((8, y, image.width - 9, y), image.getpixel((8, y)))
    width, points = letters(label, alphabet, tracking=2)
    assert width < image.width - 16
    left = (image.width - width) // 2
    top = 10 - (min(y for _, y in points) + max(y for _, y in points)) // 2
    ink = {(left + x, top + y) for x, y in points}
    draw.point(list({(x, y + 1) for x, y in ink} - ink), "#252635")
    draw.point(list(ink), CREAM)


def draw_header(name, label):
    with Image.open(GUI / "menu_header/main/menu.png") as original:
        header = original.convert("RGBA")
    heading(header, label)
    header.save(GUI / f"menu_header/main/{name}.png", optimize=True)


def draw_navigation(config_root):
    draw_menu(config_root, "main/menu", HOME, texture_relative=f"main/{HOME_FONT}")
    draw_menu(config_root, "main/sections", SECTIONS, texture_relative=f"main/{SECTIONS_FONT}")
    draw_header(HOME_FONT, "Главное меню")
    draw_header(SECTIONS_FONT, "Ещё разделы")
    fonts = ROOT / "assets/stormrise/font/menu/main"
    for name in (HOME_FONT, SECTIONS_FONT):
        font = json.loads((fonts / "menu.json").read_text(encoding="utf-8"))
        for provider in font["providers"]:
            file = provider.get("file")
            if file == "stormrise:gui/slots/main/menu.png":
                provider["file"] = f"stormrise:gui/slots/main/{name}.png"
            if file == "stormrise:gui/menu_header/main/menu.png":
                provider["file"] = f"stormrise:gui/menu_header/main/{name}.png"
        (fonts / f"{name}.json").write_text(json.dumps(font, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bmenu", type=Path, help="directory containing menu/main and menu/shop")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--navigation", action="store_true", help="draw the two-page /menu layout")
    mode.add_argument("--kits", action="store_true", help="draw the /kit tiles and leave its back button intact")
    args = parser.parse_args()
    if args.navigation:
        draw_navigation(args.bmenu)
    elif args.kits:
        draw_menu(args.bmenu, "kits/main", KITS)
    else:
        draw_menu(args.bmenu, "main/menu", MAIN)
        draw_menu(args.bmenu, "shop/crown", CROWN)
