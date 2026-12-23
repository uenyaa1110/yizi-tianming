```json
{
 "level": 2,
 "title": "第二扇門・林與河",
 "intro": "拆合字義，渡過林河點亮彼岸的燈",
 "prologue": [
  "穿過第一扇門後，耳邊只剩風擦過樹梢與低低的水聲。",
  "一條大河橫在眼前，對岸殘燈熄滅，濃霧遮住了去路。",
  "這裡的關卡沒有唯一答案，但每一次落字，都會改變周圍的世界。"
 ],
 "epilogue": [
  "暖黃的燈火升起，厚重河霧一寸寸往後退開。",
  "光束掠過漆黑水面，照見遠方層疊的山影與隱約白霧。",
  "霧盡之處，傳來了第三聲沉靜的鐘響。"
 ],
 "rows": [
  "                                            ",
  "   TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT       ",
  "  TTh....g...T.=......K..d....a....m.TTTT   ",
  " T...........B...w..R.K.=...............T   ",
  " T.@.........B.....o..K..k.........v....T   ",
  " T...........B.....R..~.................T   ",
  " T...........T......R.K.................T   ",
  " T..q....s...T.TT.....K.................T   ",
  " T....=......B.C......K.................T   ",
  "  T..........B......=.K..=............=.T   ",
  "  TTTTTTTTTTTTTTTTTT..K.................T   ",
  "                    TTTRRRRRRRMMRMMRRKKRR   ",
  "                      RRRRRRRR..........R   ",
  "      RRRRRRRRRRRRRRRRR......R........=.R   ",
  " RRRRRR...~......WWW..j...z..D..........R   ",
  " R.....=..RRR.oR.WWW.........D.....y....R   ",
  " RMMM.....R......WWW.........R....xx....R   ",
  " R.GM.....RRRRRRRWWW.........D..........R   ",
  " RMMM.........p..WWW.........D..........R   ",
  " R..........RRRRRWWW.u..i.1..R......x...R   ",
  " R.q..........C..WWW.......C.D........=.R   ",
  "  R...h.e...2....WWW....h....D.........R    ",
  "   RRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRRR     ",
  "                                            "
 ],
 "regions": [
  {"name": "醒林古道", "rect": [1, 1, 10, 13], "art": "region2"},
  {"name": "淺溪石灘", "rect": [1, 13, 11, 40], "art": "region3"},
  {"name": "靜水大河", "rect": [11, 17, 22, 40], "art": "region3"},
  {"name": "彼岸古亭", "rect": [13, 1, 22, 17], "art": "region4"}
 ],
 "legend": {
  "T": {"layer": "block", "char": "樹", "color": [0.18, 0.58, 0.24]},
  "B": {"layer": "block", "char": "木", "color": [0.58, 0.4, 0.2]},
  "R": {"layer": "block", "char": "岩", "color": [0.46, 0.48, 0.54]},
  "K": {"layer": "block", "char": "溪", "color": [0.18, 0.62, 0.9]},
  "M": {"layer": "block", "char": "霧", "color": [0.68, 0.74, 0.84]},
  "D": {"layer": "block", "char": "瘴", "color": [0.68, 0.28, 0.62]},
  "W": {"layer": "block", "char": "河", "color": [0.12, 0.42, 0.88]},
  "~": {"layer": "fill", "char": "淺", "color": [0.32, 0.82, 0.95]},
  "o": {"layer": "push", "char": "石", "color": [0.8, 0.76, 0.68]},
  "x": {"layer": "hazard", "char": "棘", "color": [0.92, 0.24, 0.28]},
  "=": {"layer": "decor", "char": "苔", "color": [0.22, 0.5, 0.3]}
 },
 "pickups": {
  "h": {"char": "休", "infinite": true},
  "q": {"char": "秋", "infinite": true},
  "g": {"char": "戈", "infinite": true},
  "s": {"char": "石", "infinite": false},
  "d": {"char": "日", "infinite": true},
  "a": {"char": "干", "infinite": true},
  "m": {"char": "月", "infinite": true},
  "k": {"char": "口", "infinite": true},
  "v": {"char": "欠", "infinite": true},
  "j": {"char": "喬", "infinite": true},
  "z": {"char": "竹", "infinite": true},
  "u": {"char": "土", "infinite": true},
  "i": {"char": "是", "infinite": true},
  "e": {"char": "目", "infinite": false}
 },
 "monsters": {
  "w": {"char": "狼", "color": [0.96, 0.4, 0.22], "dir": [1, 0], "weak": ["火", "炎"], "drop": ""},
  "y": {"char": "鴉", "color": [0.72, 0.54, 0.98], "dir": [0, 1], "weak": ["吹", "炎"], "drop": ""},
  "p": {"char": "影", "color": [0.56, 0.68, 0.96], "dir": [1, 0], "weak": ["明", "炎", "燈"], "drop": ""}
 },
 "npcs": {
  "1": {
   "char": "翁",
   "name": "老擺渡人",
   "color": [0.96, 0.8, 0.44],
   "portrait": "npc1",
   "talk": [
    "這條大河夜裡起霧，舊船早就沉進水底了。",
    "林風寒涼，若能給我一字「休」，讓我歇口氣。",
    "我便把舊燈座託付給你，順帶提點渡河的法子。"
   ],
   "want": "休",
   "give": "登",
   "thanks": [
    "多謝這份安歇，老朽心裡總算踏實下來。",
    "收好這枚「登」字，對岸殘燈正等著它。",
    "木可成樑、竹可浮水、土可築障，各有險夷。"
   ],
   "after": [
    "彼岸霧裡有影徘徊，帶一點光或繞遠路都好。",
    "點亮那盞燈，也許能照見更遠的鐘聲。"
   ],
   "hide": [],
   "show": []
  },
  "2": {
   "char": "童",
   "name": "提燈孩童",
   "color": [0.98, 0.9, 0.54],
   "portrait": "npc4",
   "talk": [
    "你真的渡過這條大河了呀。",
    "亭裡的燈熄了好久，連遠山的鐘聲都變得模糊。",
    "光有燈座點不亮霧，還得從秋意裡借一點暖火。"
   ],
   "want": "",
   "give": "",
   "thanks": [],
   "after": [
    "快去點亮它吧，我也在這裡等天色透亮。"
   ],
   "hide": [],
   "show": []
  }
 },
 "blanks": [
  {
   "text": "枯林封道，以□開路",
   "row": 5,
   "col": 3,
   "vertical": false,
   "swap": false,
   "start": "",
   "options": [
    {
     "answer": "焚",
     "hide": [[3, 13], [4, 13], [5, 13]],
     "show": [
      {"char": "燼", "row": 3, "col": 13, "color": [0.95, 0.45, 0.18]},
      {"char": "燼", "row": 4, "col": 13, "color": [0.95, 0.45, 0.18]},
      {"char": "燼", "row": 5, "col": 13, "color": [0.95, 0.45, 0.18]}
     ],
     "behave": [{"monster": [3, 17], "mode": "chase"}],
     "feedback": "烈火燒開寬闊北徑，焦煙卻驚醒了林邊的狼。",
     "solves": true
    },
    {
     "answer": "伐",
     "hide": [[8, 13], [9, 13]],
     "show": [
      {"char": "材", "row": 8, "col": 13, "color": [0.76, 0.56, 0.3]},
      {"char": "材", "row": 9, "col": 13, "color": [0.76, 0.56, 0.3]}
     ],
     "behave": [{"monster": [3, 17], "mode": "sleep"}],
     "feedback": "落木無聲，南徑雖繞遠，狼仍靜靜沉睡。",
     "solves": true
    }
   ],
   "tips": [
    "試著把林中拾到的字拆開，看看能重組出哪些開路的字。",
    "火加林可開北徑，人加戈可開南徑，兩者對狼的影響不同。"
   ]
  },
  {
   "text": "霧鎖溪峽，借□開途",
   "row": 7,
   "col": 26,
   "vertical": false,
   "swap": false,
   "start": "",
   "options": [
    {
     "answer": "旱",
     "hide": [[11, 37], [11, 38]],
     "show": [
      {"char": "沙", "row": 11, "col": 37, "color": [0.9, 0.78, 0.45]},
      {"char": "沙", "row": 11, "col": 38, "color": [0.9, 0.78, 0.45]}
     ],
     "behave": [],
     "feedback": "東側溪水乾涸見底，直通渡口東岸，但霧中黑鴉未散。",
     "solves": true
    },
    {
     "answer": "吹",
     "hide": [[11, 30], [11, 31]],
     "show": [
      {"char": "風", "row": 11, "col": 30, "color": [0.58, 0.9, 0.85]},
      {"char": "風", "row": 11, "col": 31, "color": [0.58, 0.9, 0.85]}
     ],
     "behave": [{"monster": [15, 35], "mode": "flee"}],
     "feedback": "一陣清風吹開西霧，連對岸的黑鴉也被嚇飛了。",
     "solves": true
    },
    {
     "answer": "明",
     "hide": [[11, 33], [11, 34]],
     "show": [
      {"char": "光", "row": 11, "col": 33, "color": [0.98, 0.92, 0.5]},
      {"char": "光", "row": 11, "col": 34, "color": [0.98, 0.92, 0.5]}
     ],
     "behave": [{"monster": [3, 17], "mode": "sleep"}],
     "feedback": "清光照透中央霧峽，林中焦躁的狼也安穩睡去。",
     "solves": true
    }
   ],
   "tips": [
    "淺灘上的日、干、月、口、欠，能化出三種截然不同的開路法。",
    "日加干可止水，口加欠可生風，日加月可照霧安獸。"
   ]
  },
  {
   "text": "獸霧鎖渡，以□安之",
   "row": 18,
   "col": 31,
   "vertical": false,
   "swap": false,
   "start": "",
   "options": [
    {
     "answer": "休",
     "hide": [[20, 29], [21, 29]],
     "show": [
      {"char": "安", "row": 20, "col": 29, "color": [0.52, 0.88, 0.62]},
      {"char": "安", "row": 21, "col": 29, "color": [0.52, 0.88, 0.62]}
     ],
     "behave": [{"monster": [3, 17], "mode": "sleep"}],
     "feedback": "南口瘴氣靜靜散去，正通向等候許久的老擺渡人。",
     "solves": true
    },
    {
     "answer": "和",
     "hide": [[17, 29], [18, 29]],
     "show": [
      {"char": "和", "row": 17, "col": 29, "color": [0.68, 0.92, 0.54]},
      {"char": "和", "row": 18, "col": 29, "color": [0.68, 0.92, 0.54]}
     ],
     "behave": [
      {"monster": [3, 17], "mode": "still"},
      {"monster": [15, 35], "mode": "still"}
     ],
     "feedback": "一片祥和撫平中央瘴氣，林獸與霧鴉皆止步不動。",
     "solves": true
    },
    {
     "answer": "炎",
     "hide": [[14, 29], [15, 29]],
     "show": [
      {"char": "焰", "row": 14, "col": 29, "color": [0.98, 0.42, 0.22]},
      {"char": "焰", "row": 15, "col": 29, "color": [0.98, 0.42, 0.22]}
     ],
     "behave": [
      {"monster": [15, 35], "mode": "flee"},
      {"monster": [3, 17], "mode": "chase"}
     ],
     "feedback": "烈焰逼開北側瘴關，驚走黑鴉，卻也讓狼再度追來。",
     "solves": true
    }
   ],
   "tips": [
    "拆開林中的兩個複合字，想想面對惡獸與瘴霧的幾種應對方式。",
    "人與木相倚、禾與口相合、兩火相疊，各能打開北、中、南不同的渡關。"
   ]
  },
  {
   "text": "大河滔滔，憑□渡岸",
   "row": 16,
   "col": 20,
   "vertical": false,
   "swap": false,
   "start": "",
   "options": [
    {
     "answer": "橋",
     "hide": [[18, 17], [18, 18], [18, 19]],
     "show": [
      {"char": "橋", "row": 18, "col": 17, "color": [0.85, 0.64, 0.34]},
      {"char": "橋", "row": 18, "col": 18, "color": [0.85, 0.64, 0.34]},
      {"char": "橋", "row": 18, "col": 19, "color": [0.85, 0.64, 0.34]}
     ],
     "behave": [],
     "feedback": "窄窄的木橋橫跨中央河面，直對著彼岸遊蕩的黑影。",
     "solves": true
    },
    {
     "answer": "筏",
     "hide": [[20, 19], [20, 18], [21, 18], [21, 17], [20, 17]],
     "show": [
      {"char": "筏", "row": 20, "col": 19, "color": [0.46, 0.82, 0.5]},
      {"char": "筏", "row": 20, "col": 18, "color": [0.46, 0.82, 0.5]},
      {"char": "筏", "row": 21, "col": 18, "color": [0.46, 0.82, 0.5]},
      {"char": "筏", "row": 21, "col": 17, "color": [0.46, 0.82, 0.5]},
      {"char": "筏", "row": 20, "col": 17, "color": [0.46, 0.82, 0.5]}
     ],
     "behave": [],
     "feedback": "竹筏繞過漩渦，安穩漂抵南灣，避開了對岸黑影。",
     "solves": true
    },
    {
     "answer": "堤",
     "hide": [[14, 17], [14, 18], [14, 19], [15, 17], [15, 18], [15, 19]],
     "show": [
      {"char": "堤", "row": 14, "col": 17, "color": [0.78, 0.68, 0.48]},
      {"char": "堤", "row": 14, "col": 18, "color": [0.78, 0.68, 0.48]},
      {"char": "堤", "row": 14, "col": 19, "color": [0.78, 0.68, 0.48]},
      {"char": "堤", "row": 15, "col": 17, "color": [0.78, 0.68, 0.48]},
      {"char": "堤", "row": 15, "col": 18, "color": [0.78, 0.68, 0.48]},
      {"char": "堤", "row": 15, "col": 19, "color": [0.78, 0.68, 0.48]}
     ],
     "behave": [],
     "feedback": "寬闊的土堤築起在北岸，但對面還有一道石溪得先填平。",
     "solves": true
    }
   ],
   "tips": [
    "渡亭旁的喬、竹、土、是，搭配林中拆出的字就能渡河。",
    "木加喬成窄路直遇黑影，土加是成寬路須推石，竹加伐可繞往南灣。"
   ]
  },
  {
   "text": "長夜將盡，點□照霧",
   "row": 18,
   "col": 5,
   "vertical": false,
   "swap": false,
   "start": "",
   "options": [
    {
     "answer": "燈",
     "hide": [[16, 2], [16, 3], [16, 4], [17, 4], [18, 2], [18, 3], [18, 4]],
     "show": [
      {"char": "光", "row": 16, "col": 2, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 16, "col": 3, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 16, "col": 4, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 17, "col": 4, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 18, "col": 2, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 18, "col": 3, "color": [1.0, 0.9, 0.4]},
      {"char": "光", "row": 18, "col": 4, "color": [1.0, 0.9, 0.4]}
     ],
     "behave": [
      {"monster": [3, 17], "mode": "sleep"},
      {"monster": [15, 35], "mode": "sleep"},
      {"monster": [18, 14], "mode": "sleep"}
     ],
     "feedback": "暖光頓時驅散霧環，林河之間的一切都安靜地睡去。",
     "solves": true
    }
   ],
   "tips": [
    "把老擺渡人託付的字，與能帶來溫暖光亮的字合起來。",
    "別用木或目去湊數，拆開旁邊的秋字找真正能點亮的偏旁。"
   ]
  }
 ],
 "hints": [
  {"text": "休拆人木，秋拆禾火", "row": 3, "col": 3, "vertical": false},
  {"text": "林深獸伏，用火須慎", "row": 6, "col": 3, "vertical": false},
  {"text": "狼畏炎火，鴉懼清風", "row": 9, "col": 26, "vertical": false},
  {"text": "火與燈座，缺一不明", "row": 19, "col": 2, "vertical": false},
  {"text": "暗影畏光，南可避之", "row": 17, "col": 20, "vertical": false}
 ],
 "recipes": [
  ["人", "木", "休"],
  ["禾", "火", "秋"],
  ["木", "木", "林"],
  ["火", "林", "焚"],
  ["人", "戈", "伐"],
  ["火", "火", "炎"],
  ["日", "干", "旱"],
  ["口", "欠", "吹"],
  ["日", "月", "明"],
  ["禾", "口", "和"],
  ["木", "喬", "橋"],
  ["竹", "伐", "筏"],
  ["土", "是", "堤"],
  ["火", "登", "燈"],
  ["木", "登", "橙"],
  ["目", "登", "瞪"],
  ["石", "欠", "砍"],
  ["木", "林", "森"]
 ],
 "goal": {"char": "燈", "color": [1.0, 0.86, 0.28]},
 "clear": {
  "title": "恭喜通關第2關！",
  "sub": "燈光映開長霧，遠處鐘聲喚你走向第三扇門。",
  "button": "前往下一關"
 },
 "walkthrough": [
  ["pick", 2, 4],
  ["split", "休"],
  ["pick", 2, 4],
  ["pick", 2, 9],
  ["pick", 2, 9],
  ["combine", "人", "戈"],
  ["fill", 0, "伐"],
  ["save", 8, 15],
  ["push", 4, 18, "D", 2],
  ["push", 3, 21, "S", 1],
  ["push", 5, 20, "D", 1],
  ["pick", 4, 25],
  ["pick", 4, 35],
  ["combine", "口", "欠"],
  ["fill", 1, "吹"],
  ["fill", 2, "休"],
  ["save", 20, 27],
  ["talk", "1"],
  ["pick", 21, 24],
  ["give", "1", "休"],
  ["pick", 21, 24],
  ["split", "休"],
  ["combine", "人", "戈"],
  ["pick", 14, 26],
  ["combine", "竹", "伐"],
  ["fill", 3, "筏"],
  ["save", 20, 14],
  ["talk", "2"],
  ["pick", 20, 3],
  ["split", "秋"],
  ["combine", "火", "登"],
  ["fill", 4, "燈"],
  ["goal"]
 ]
}
```
<<DONE>>
