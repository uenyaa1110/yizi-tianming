```json
{
  "level": 5,
  "title": "曙光鏡塔",
  "intro": "借回唯一的日字，集齊晨光，推開最後一扇門",
  "prologue": [
    "夜色沉入萬面鏡壁之間，整座高塔靜得只剩星子微響。",
    "據說塔底只留著最後一道『日』字，藏在某句話裡等待被借走。",
    "你聽見極遠處傳來風聲。穿過這座塔，便該睜開眼睛了。"
  ],
  "epilogue": [
    "晨字落定，所有鏡壁同時映出溫暖的金白光芒。",
    "長夜裡借過的每一道光，此刻都在你身後靜靜合攏。",
    "微風拂過眼瞼，你深吸一口氣，緩緩睜開了雙眼。"
  ],
  "rows": [
    "                    WWWW                    ",
    "                   WW.GWW                   ",
    "                WWWWWMMWWWWW                ",
    "               W.A........A.W               ",
    "               W............W               ",
    "               W.T........T.W               ",
    "               W........2...W               ",
    "               W......M.....W               ",
    "               W......M.....W               ",
    "               W......M.....WWWWWWWWWWWWWW  ",
    "               W..z...M...T.W..T...g...T..W ",
    "    WWWWWWWWWW W......M.....W.............W ",
    "  WWWL......L.WW......M.....WSSSSSSSSSSSSSW ",
    "  LWd.......1.WWWWFFWWWWWMMWW.............W ",
    "  L.....v.....W..T......T...W.............W ",
    "  LT..........W.A..........AM..e........f.W ",
    "  LLLLFFLLLLLLW.............M...........A.W ",
    "  L.........C.W.............WWWWWWWWWWWWWWW ",
    "  L...........M.............W....WWWWWWWWWW ",
    "  L.........T.M.............W.C..W........W ",
    "  L...........W......@......M....W........W ",
    "  L.........c.W.....C...a.b.M.w.....X..Y..W ",
    "  WL.........TW.............W.........Z...W ",
    "   WWWWWWWWWWWW.............W....W........W ",
    "              WA.....T.....AWT..TWWWWWWWWWW ",
    "               WWWWWWWWWWWWWWWWWWWWWWWWWWW  ",
    "                 WWWWWWWWW                  "
  ],
  "regions": [
    {"name": "鏡底序廳", "rect": [13, 14, 26, 28], "art": "region4"},
    {"name": "星霧林階", "rect": [11, 2, 23, 14], "art": "region2"},
    {"name": "映月水庭", "rect": [9, 28, 25, 42], "art": "region3"},
    {"name": "曙光露台", "rect": [0, 15, 13, 28], "art": "region4"}
  ],
  "legend": {
    "W": {"layer": "block", "char": "牆", "color": [0.14, 0.16, 0.3]},
    "M": {"layer": "block", "char": "鏡", "color": [0.38, 0.72, 0.94]},
    "S": {"layer": "block", "char": "水", "color": [0.16, 0.42, 0.86]},
    "F": {"layer": "block", "char": "霧", "color": [0.56, 0.54, 0.78]},
    "L": {"layer": "block", "char": "林", "color": [0.16, 0.46, 0.42]},
    "T": {"layer": "decor", "char": "燈", "color": [0.95, 0.78, 0.34]},
    "A": {"layer": "decor", "char": "柱", "color": [0.62, 0.68, 0.84]},
    "X": {"layer": "word", "char": "目", "color": [0.96, 0.78, 0.3]},
    "Y": {"layer": "word", "char": "民", "color": [0.96, 0.78, 0.3]},
    "Z": {"layer": "word", "char": "青", "color": [0.46, 0.88, 0.68]}
  },
  "pickups": {
    "a": {"char": "月", "infinite": true},
    "b": {"char": "免", "infinite": true},
    "c": {"char": "光", "infinite": true},
    "d": {"char": "生", "infinite": true},
    "e": {"char": "央", "infinite": true},
    "f": {"char": "升", "infinite": true},
    "g": {"char": "青", "infinite": true}
  },
  "monsters": {
    "w": {"char": "鴉", "color": [0.8, 0.26, 0.48], "dir": [1, 0], "weak": ["晃"], "drop": ""},
    "v": {"char": "犬", "color": [0.9, 0.42, 0.26], "dir": [0, 1], "weak": ["晃"], "drop": ""},
    "z": {"char": "影", "color": [0.58, 0.22, 0.8], "dir": [0, 0], "weak": ["晨"], "drop": ""}
  },
  "npcs": {
    "1": {"char": "星", "name": "提燈孩童小星", "color": [0.96, 0.88, 0.46], "portrait": "npc4", "talk": ["你聽見了嗎？鏡子外面有人在輕輕喚你。", "這座塔裡只有一個『日』字，借出去的都要記得取回。", "把想要的字帶走以後，不妨回頭拆開舊句子看看。"], "want": "", "give": "", "thanks": [], "after": ["快天亮了，我會替你照著這一段星霧。"], "hide": [], "show": []},
    "2": {"char": "曉", "name": "提燈女曉", "color": [0.98, 0.72, 0.62], "portrait": "npc2", "talk": ["你終於穿過鏡廊，走到露台邊了。", "還記得塔底那片被你拆開的暗嗎？把殘留的『音』交給我吧。", "我替你留著最後一塊『辰』，也替你打開東側的靜階。"], "want": "音", "give": "辰", "thanks": ["夜的餘音已收妥。這枚『辰』交給你。", "東側的靜階開了。去取回最後借出的日字，迎接天明吧。"], "after": ["別怕身後的雲霧再起，這次你已站在光那邊了。"], "hide": [[13, 25], [13, 26]], "show": [{"char": "階", "row": 13, "col": 25, "color": [0.96, 0.88, 0.56]}, {"char": "階", "row": 13, "col": 26, "color": [0.96, 0.88, 0.56]}]}
  },
  "blanks": [
    {
      "text": "西門前一片□",
      "row": 18,
      "col": 16,
      "vertical": false,
      "swap": true,
      "borrow": true,
      "start": "暗",
      "options": [
        {"answer": "暗", "hide": [], "show": [], "behave": [], "feedback": "塔底重歸幽暗，西側的鏡門又緊閉起來。", "solves": false},
        {"answer": "明", "hide": [[18, 14], [19, 14]], "show": [{"char": "明", "row": 18, "col": 14, "color": [0.96, 0.86, 0.42]}, {"char": "路", "row": 19, "col": 14, "color": [0.96, 0.86, 0.42]}], "behave": [], "feedback": "明光亮起，通往星霧林階的西門打開了。", "solves": true},
        {"answer": "晚", "hide": [], "show": [], "behave": [], "feedback": "天色更晚了，西門依舊靜止不動。", "solves": false}
      ],
      "tips": ["塔底沒有現成的『日』，但這句話裡藏著一個可借走的字。", "先空手拿走『暗』並拆字，再將『日』和身旁的『月』合成放回。"]
    },
    {
      "text": "夜空垂□，東橋影鴉眠",
      "row": 23,
      "col": 17,
      "vertical": false,
      "swap": true,
      "borrow": true,
      "start": "",
      "options": [
        {"answer": "星", "hide": [[20, 28], [21, 28]], "show": [{"char": "星", "row": 20, "col": 28, "color": [0.76, 0.88, 1.0]}, {"char": "橋", "row": 21, "col": 28, "color": [0.76, 0.88, 1.0]}], "behave": [{"monster": [21, 30], "mode": "sleep"}], "feedback": "星子垂落，東門開啟，守橋的影鴉安然入睡。", "solves": true},
        {"answer": "明", "hide": [], "show": [], "behave": [], "feedback": "光芒雖亮，卻不像夜空垂落的碎點。", "solves": false},
        {"answer": "晃", "hide": [], "show": [], "behave": [], "feedback": "強光亂晃，影鴉依然盤踞東門後。", "solves": false},
        {"answer": "晚", "hide": [], "show": [], "behave": [], "feedback": "暮晚降臨，東橋仍隱沒在鏡壁後。", "solves": false}
      ],
      "tips": ["拿了西邊的新字後，不妨回到西門取回並拆開原本的字。", "夜空裡一閃一閃垂掛著的，是用『日』與『生』合出的字。"]
    },
    {
      "text": "雲散天□，塔影伏地眠",
      "row": 16,
      "col": 17,
      "vertical": false,
      "swap": true,
      "borrow": true,
      "start": "",
      "options": [
        {"answer": "晴", "hide": [[13, 18], [13, 19]], "show": [{"char": "晴", "row": 13, "col": 18, "color": [0.58, 0.86, 0.98]}, {"char": "梯", "row": 13, "col": 19, "color": [0.58, 0.86, 0.98]}], "behave": [{"monster": [10, 18], "mode": "sleep"}], "feedback": "雲開見晴，北側雲霧退散，露台上的塔影伏地沉睡。", "solves": true},
        {"answer": "昇", "hide": [], "show": [], "behave": [], "feedback": "日光欲昇，雲層卻仍緊鎖著北側露台。", "solves": false},
        {"answer": "明", "hide": [], "show": [], "behave": [], "feedback": "意境相近，卻解不開陰雲遮蔽的霧。", "solves": false},
        {"answer": "晚", "hide": [], "show": [], "behave": [], "feedback": "夜色更晚，塔影似乎更躁動了。", "solves": false},
        {"answer": "星", "hide": [], "show": [], "behave": [], "feedback": "星光屬夜，散不去雲散後的霧。", "solves": false}
      ],
      "tips": ["需要東邊水庭北岸的字，與『日』合出好天氣。", "想想『雲散天□』這句成語，填上那個代表萬里無雲的字。"]
    },
    {
      "text": "霧廊透□，鏡犬怯退避",
      "row": 20,
      "col": 3,
      "vertical": false,
      "swap": true,
      "borrow": false,
      "start": "月",
      "options": [
        {"answer": "月", "hide": [], "show": [], "behave": [], "feedback": "微弱月色柔柔落下，霧障與鏡犬都回到原樣。", "solves": false},
        {"answer": "光", "hide": [[16, 6], [16, 7]], "show": [{"char": "光", "row": 16, "col": 6, "color": [0.98, 0.9, 0.44]}, {"char": "道", "row": 16, "col": 7, "color": [0.98, 0.9, 0.44]}], "behave": [{"monster": [14, 8], "mode": "flee"}], "feedback": "澄澈白光貫穿霧廊，鏡犬退到一邊讓開道路。", "solves": true}
      ],
      "tips": ["月色太柔和，穿不透林階深處的霧。", "撿起角落更明亮的單字，與句中的『月』交換。"]
    },
    {
      "text": "池水相□，彼岸浮橋影",
      "row": 14,
      "col": 30,
      "vertical": false,
      "swap": true,
      "borrow": true,
      "start": "",
      "options": [
        {"answer": "映", "hide": [[12, 35], [12, 36]], "show": [{"char": "映", "row": 12, "col": 35, "color": [0.56, 0.88, 0.96]}, {"char": "影", "row": 12, "col": 36, "color": [0.56, 0.88, 0.96]}], "behave": [], "feedback": "池水映照鏡面，一座浮影石橋橫跨水面。", "solves": true},
        {"answer": "明", "hide": [], "show": [], "behave": [], "feedback": "水面雖亮，卻沒有浮現對岸的橋影。", "solves": false},
        {"answer": "晃", "hide": [], "show": [], "behave": [], "feedback": "波光晃動太劇，橋影碎成一片。", "solves": false},
        {"answer": "昇", "hide": [], "show": [], "behave": [], "feedback": "水霧微昇，依舊踏不過去。", "solves": false}
      ],
      "tips": ["先借走東門的『星』並拆開，再看看水庭裡的新字。", "鏡子與水面最常做的動作，由『日』與『央』組成。"]
    },
    {
      "text": "守衛安□，廊自開",
      "row": 19,
      "col": 34,
      "vertical": false,
      "swap": false,
      "push": true,
      "start": "",
      "options": [
        {"answer": "眠", "hide": [[15, 28], [16, 28]], "show": [{"char": "眠", "row": 15, "col": 28, "color": [0.68, 0.82, 0.98]}, {"char": "廊", "row": 16, "col": 28, "color": [0.68, 0.82, 0.98]}], "behave": [], "feedback": "守衛沉沉睡去，序廳東北側的鏡廊永久開啟。", "solves": true}
      ],
      "tips": ["房內三個字塊可以推合，若合錯了按 R 就能還原。", "要讓守衛靜下來，請將『目』推向『民』，再推入空格。"]
    },
    {
      "text": "長夜已盡，□光終臨",
      "row": 4,
      "col": 18,
      "vertical": false,
      "swap": false,
      "start": "",
      "options": [
        {"answer": "晨", "hide": [[2, 21], [2, 22]], "show": [{"char": "晨", "row": 2, "col": 21, "color": [1.0, 0.88, 0.42]}, {"char": "光", "row": 2, "col": 22, "color": [1.0, 0.88, 0.42]}], "behave": [], "feedback": "第一縷晨光照進塔頂，最後的鏡門轟然消散。", "solves": true}
      ],
      "tips": ["手裡有曉給的『辰』，還缺一個一直借出去的字。", "循東側靜階回到序廳，取回並拆開『晴』，再合出最後的答案。"]
    }
  ],
  "hints": [
    {"text": "塔無別日，拆暗可得", "row": 22, "col": 17, "vertical": false},
    {"text": "借出之字，空手可返", "row": 15, "col": 18, "vertical": false},
    {"text": "推錯可按R重來", "row": 23, "col": 34, "vertical": false},
    {"text": "靜階通塔頂", "row": 11, "col": 23, "vertical": false}
  ],
  "recipes": [
    ["日", "月", "明"],
    ["日", "音", "暗"],
    ["日", "生", "星"],
    ["日", "青", "晴"],
    ["日", "央", "映"],
    ["日", "光", "晃"],
    ["日", "辰", "晨"],
    ["日", "免", "晚"],
    ["日", "升", "昇"],
    ["目", "民", "眠"],
    ["目", "青", "睛"]
  ],
  "goal": {"char": "晨", "color": [1.0, 0.9, 0.46]},
  "clear": {"title": "恭喜通關第五關！", "sub": "晨光照滿鏡塔，你終於從長夢中醒來。", "button": "睜開雙眼"},
  "walkthrough": [
    ["save", 21, 20],
    ["pick", 21, 24],
    ["take", 0],
    ["split", "暗"],
    ["combine", "日", "月"],
    ["fill", 0, "明"],
    ["save", 17, 12],
    ["pick", 21, 12],
    ["swap", 3, "光"],
    ["talk", "1"],
    ["pick", 13, 4],
    ["take", 0],
    ["split", "明"],
    ["combine", "日", "生"],
    ["fill", 1, "星"],
    ["save", 19, 30],
    ["push", 21, 35, "D", 3],
    ["push", 21, 40, "A", 2],
    ["push", 22, 37, "W", 2],
    ["take", 1],
    ["split", "星"],
    ["pick", 15, 31],
    ["combine", "日", "央"],
    ["fill", 4, "映"],
    ["pick", 10, 35],
    ["take", 4],
    ["split", "映"],
    ["combine", "日", "青"],
    ["fill", 2, "晴"],
    ["give", "2", "音"],
    ["take", 2],
    ["split", "晴"],
    ["combine", "日", "辰"],
    ["fill", 6, "晨"],
    ["goal"]
  ]
}
```
<<DONE>>
