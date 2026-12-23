```json
{
  "level": 3,
  "title": "第三扇門・霧中鐘聲",
  "intro": "改寫石句、借光渡霧，敲響沉睡的古鐘",
  "prologue": ["穿過第二扇門，濃霧與深淵漫開成一座寂靜的鐘庭。", "地上刻著的句子彷彿還活著，每換一個字，霧與影便跟著改變。", "遠方傳來微弱的回音，似乎在等著誰敲響那口古鐘。"],
  "epilogue": ["古鐘鳴響，沉厚的餘韻一層層盪開，逼退了滿庭濃霧。", "可當你伸手觸碰鐘身時，夢境並未如願碎裂醒來。", "第三扇門悄然開啟，門後卻是一座正下著細雨的幽靜庭院。"],
  "rows": [
    "                   #######                   ",
    "                   #.....#        #######    ",
    "                   #..q..#        #.....#    ",
    "            ########.....######   #..u..#    ",
    "            ##A....##SS###...######.....#### ",
    "##############..BBBB.....BBBB#....##DD###.A# ",
    "#A...P......A#...k........2..#.P...........# ",
    "#............W...........j...S.C...........# ",
    "#.z..........W.C.............S...........e.# ",
    "#............#...b..r..w.X...#.........m...# ",
    "#...@........#A.............P#.....X.......# ",
    "#.d....1....##################...........n.# ",
    "#..........................A##.............# ",
    "#..h..v.....................FF.O.O.........# ",
    "#A.........P...............A##.............# ",
    "###SS#########..............##............A# ",
    " #.....#    #############F#####DD############",
    " #..y..#             #A.#F#....C..#...P#...A#",
    " #.....#             #......X.....#....#....#",
    " #######             #...O........#....#....#",
    "                     #............W....#....#",
    "                     #...O........W....W....#",
    "                     #............#....###W##",
    "                     #.....#..t...####A#....#",
    "                     #A...........######P.G.#",
    "                     ###################....#",
    "                                      #######"
  ],
  "regions": [
    {"name": "霧門前庭", "rect": [5, 0, 19, 13], "art": "region4"},
    {"name": "影迴廊", "rect": [0, 12, 11, 30], "art": "region2"},
    {"name": "寂鐘台", "rect": [1, 29, 16, 43], "art": "region3"},
    {"name": "鐘心殿", "rect": [16, 21, 26, 44], "art": "region1"}
  ],
  "legend": {
    "#": {"layer": "block", "char": "牆", "color": [0.24, 0.27, 0.36]},
    "W": {"layer": "block", "char": "霧", "color": [0.46, 0.68, 0.78]},
    "S": {"layer": "block", "char": "影", "color": [0.34, 0.16, 0.48]},
    "D": {"layer": "block", "char": "門", "color": [0.62, 0.38, 0.18]},
    "A": {"layer": "block", "char": "淵", "color": [0.06, 0.08, 0.18]},
    "B": {"layer": "block", "char": "碑", "color": [0.44, 0.5, 0.58]},
    "F": {"layer": "fill", "char": "淵", "color": [0.16, 0.28, 0.52]},
    "O": {"layer": "push", "char": "石", "color": [0.72, 0.68, 0.58]},
    "X": {"layer": "hazard", "char": "裂", "color": [0.85, 0.22, 0.26]},
    "P": {"layer": "decor", "char": "燈", "color": [0.96, 0.74, 0.26]}
  },
  "pickups": {
    "d": {"char": "日", "infinite": true},
    "z": {"char": "閒", "infinite": false},
    "h": {"char": "心", "infinite": true},
    "v": {"char": "亡", "infinite": true},
    "y": {"char": "相", "infinite": false},
    "b": {"char": "白", "infinite": true},
    "k": {"char": "口", "infinite": true},
    "r": {"char": "人", "infinite": true},
    "w": {"char": "木", "infinite": true},
    "q": {"char": "鳥", "infinite": true},
    "e": {"char": "目", "infinite": true},
    "n": {"char": "民", "infinite": true},
    "u": {"char": "休", "infinite": false}
  },
  "monsters": {
    "j": {"char": "影", "color": [0.72, 0.24, 0.96], "dir": [0, 0], "weak": [], "drop": ""},
    "m": {"char": "鬼", "color": [0.24, 0.88, 0.72], "dir": [0, 1], "weak": ["明", "音"], "drop": ""},
    "t": {"char": "魂", "color": [0.94, 0.46, 0.22], "dir": [1, 0], "weak": ["眠", "休"], "drop": ""}
  },
  "npcs": {
    "1": {
      "char": "童",
      "name": "提燈孩童",
      "color": [0.98, 0.82, 0.36],
      "portrait": "npc4",
      "talk": ["別怕，這座庭院裡的句子並不是刻死的石頭。", "站到亮著的方格上按空白鍵，就能把句子裡的字換下來。", "換下的字會回到行囊，拆開合字，也許藏著意想不到的用法。"],
      "want": "",
      "give": "",
      "thanks": [],
      "after": ["去試試把前庭那句改掉吧，換下來的字別急著丟。"],
      "hide": [],
      "show": []
    },
    "2": {
      "char": "守",
      "name": "霧中守門人",
      "color": [0.76, 0.68, 0.96],
      "portrait": "npc5",
      "talk": ["那道黑影無法擊散，唯有改寫句子裡牠與你的關係。", "你若能帶給我一個代表思念與念頭的字，我便送你一分安眠。"],
      "want": "想",
      "give": "眠",
      "thanks": ["你果然還記得在夢裡思考。", "收下這個安眠之字吧，後方的舊碑我也替你撥開霧氣了。"],
      "after": ["有些字只有一份，離開之前記得想好怎麼借用。"],
      "hide": [[5, 25], [5, 26], [5, 27], [5, 28]],
      "show": [
        {"char": "拆", "row": 5, "col": 25, "color": [0.85, 0.78, 0.98]},
        {"char": "閉", "row": 5, "col": 26, "color": [0.85, 0.78, 0.98]},
        {"char": "得", "row": 5, "col": 27, "color": [0.85, 0.78, 0.98]},
        {"char": "門", "row": 5, "col": 28, "color": [0.85, 0.78, 0.98]}
      ]
    }
  },
  "blanks": [
    {
      "text": "此路□",
      "row": 9,
      "col": 7,
      "vertical": false,
      "swap": true,
      "start": "暗",
      "options": [
        {
          "answer": "暗",
          "hide": [[15, 3], [15, 4]],
          "show": [
            {"char": "暗", "row": 15, "col": 3, "color": [0.58, 0.36, 0.85]},
            {"char": "開", "row": 15, "col": 4, "color": [0.58, 0.36, 0.85]}
          ],
          "behave": [],
          "feedback": "暗意籠罩，東側濃霧合攏，西南影窟反而敞開了。",
          "solves": false
        },
        {
          "answer": "明",
          "hide": [[7, 13], [8, 13]],
          "show": [
            {"char": "光", "row": 7, "col": 13, "color": [0.98, 0.86, 0.38]},
            {"char": "開", "row": 8, "col": 13, "color": [0.98, 0.86, 0.38]}
          ],
          "behave": [],
          "feedback": "微光驟明，東側霧路敞開，西南影窟隱入光中。",
          "solves": true
        },
        {"answer": "悶", "hide": [], "show": [], "behave": [], "feedback": "空氣鬱悶停滯，濃霧與影窟都緊緊閉合。", "solves": false}
      ],
      "tips": ["霧色太濃，把這條路的狀態改成相反的樣子吧。", "試著拆開角落撿到的那個合字，把其中的夜晚之光與白晝相合。"]
    },
    {
      "text": "影□我",
      "row": 7,
      "col": 19,
      "vertical": false,
      "swap": true,
      "start": "追",
      "options": [
        {
          "answer": "追",
          "hide": [],
          "show": [],
          "behave": [
            {"monster": [7, 25], "mode": "chase"}
          ],
          "feedback": "黑影緊追著你，東側影幕封得嚴實。",
          "solves": false
        },
        {
          "answer": "怕",
          "hide": [[7, 29], [8, 29]],
          "show": [
            {"char": "退", "row": 7, "col": 29, "color": [0.65, 0.85, 0.98]},
            {"char": "散", "row": 8, "col": 29, "color": [0.65, 0.85, 0.98]}
          ],
          "behave": [
            {"monster": [7, 25], "mode": "flee"}
          ],
          "feedback": "黑影畏懼地退入霧角，東側影幕隨之散開。",
          "solves": true
        },
        {
          "answer": "忘",
          "hide": [[4, 21], [4, 22]],
          "show": [
            {"char": "靜", "row": 4, "col": 21, "color": [0.76, 0.62, 0.98]},
            {"char": "入", "row": 4, "col": 22, "color": [0.76, 0.62, 0.98]}
          ],
          "behave": [
            {"monster": [7, 25], "mode": "sleep"}
          ],
          "feedback": "黑影忘了你的存在，安靜沉睡，北邊忘塵龕悄然開啟。",
          "solves": false
        },
        {
          "answer": "問",
          "hide": [[5, 16], [5, 17], [5, 18], [5, 19]],
          "show": [
            {"char": "拆", "row": 5, "col": 16, "color": [0.95, 0.82, 0.42]},
            {"char": "暗", "row": 5, "col": 17, "color": [0.95, 0.82, 0.42]},
            {"char": "得", "row": 5, "col": 18, "color": [0.95, 0.82, 0.42]},
            {"char": "音", "row": 5, "col": 19, "color": [0.95, 0.82, 0.42]}
          ],
          "behave": [
            {"monster": [7, 25], "mode": "still"}
          ],
          "feedback": "黑影停下腳步歪著頭，石碑裂開，露出四個發光的字。",
          "solves": false
        }
      ],
      "tips": ["追逐的黑影無法擊退，但你可以改寫牠對你的態度。", "讓牠心生畏懼就能開東路；若心失去記憶，北邊小龕或許會顯現。"]
    },
    {
      "text": "鐘樓□",
      "row": 11,
      "col": 35,
      "vertical": false,
      "swap": true,
      "start": "閉",
      "options": [
        {"answer": "閉", "hide": [], "show": [], "behave": [], "feedback": "鐘樓緊閉，霧鬼在東廊來回巡視。", "solves": false},
        {
          "answer": "暗",
          "hide": [[5, 36], [5, 37]],
          "show": [
            {"char": "幽", "row": 5, "col": 36, "color": [0.58, 0.42, 0.9]},
            {"char": "開", "row": 5, "col": 37, "color": [0.58, 0.42, 0.9]}
          ],
          "behave": [
            {"monster": [9, 39], "mode": "still"}
          ],
          "feedback": "鐘樓沉入暗色，北側暗閣打開了，霧鬼停在角落一動不動。",
          "solves": false
        },
        {
          "answer": "明",
          "hide": [[16, 31], [16, 32]],
          "show": [
            {"char": "通", "row": 16, "col": 31, "color": [0.98, 0.86, 0.36]},
            {"char": "殿", "row": 16, "col": 32, "color": [0.98, 0.86, 0.36]}
          ],
          "behave": [
            {"monster": [9, 39], "mode": "sleep"}
          ],
          "feedback": "燈火映亮鐘樓，通往鐘心殿的大門敞開，霧鬼也陷入沉睡。",
          "solves": true
        },
        {
          "answer": "休",
          "hide": [],
          "show": [],
          "behave": [
            {"monster": [9, 39], "mode": "sleep"}
          ],
          "feedback": "鐘樓暫歇，霧鬼安然睡去，但南側大門依舊關閉。",
          "solves": false
        }
      ],
      "tips": ["這座鐘樓既暗且封，點亮它才能進入南方的內殿。", "整場夢只有一枚月亮；先把石塊推成歸橋，回前庭把第一個亮字借過來。"]
    },
    {
      "text": "心門□",
      "row": 19,
      "col": 29,
      "vertical": false,
      "swap": true,
      "start": "悶",
      "options": [
        {"answer": "悶", "hide": [], "show": [], "behave": [], "feedback": "心門沉悶，東側的霧障依舊擋在內殿前。", "solves": false},
        {
          "answer": "忘",
          "hide": [],
          "show": [],
          "behave": [
            {"monster": [23, 30], "mode": "sleep"}
          ],
          "feedback": "心門遺忘煩擾，遊魂也跟著沉睡，但霧障仍未散去。",
          "solves": false
        },
        {
          "answer": "閉",
          "hide": [],
          "show": [],
          "behave": [
            {"monster": [23, 30], "mode": "still"}
          ],
          "feedback": "心門緊閉，連遊魂都停住了腳步。",
          "solves": false
        },
        {
          "answer": "明",
          "hide": [[20, 34], [21, 34]],
          "show": [
            {"char": "澈", "row": 20, "col": 34, "color": [0.98, 0.9, 0.45]},
            {"char": "開", "row": 21, "col": 34, "color": [0.98, 0.9, 0.45]}
          ],
          "behave": [
            {"monster": [23, 30], "mode": "sleep"}
          ],
          "feedback": "心門敞亮，內殿霧障消散，遊魂化作靜默的微光。",
          "solves": true
        }
      ],
      "tips": ["最後一道霧障連著你的心門，讓它透進光亮吧。", "推開西側的石塊搭成歸橋，回鐘樓把那道光再次借到這裡。"]
    },
    {
      "text": "聽見鐘□",
      "row": 19,
      "col": 35,
      "vertical": false,
      "swap": false,
      "start": "",
      "options": [
        {
          "answer": "音",
          "hide": [[21, 39]],
          "show": [
            {"char": "響", "row": 21, "col": 39, "color": [0.98, 0.8, 0.3]}
          ],
          "behave": [],
          "feedback": "微弱的聲響在霧中盪開，通往東側的封印解開了。",
          "solves": true
        },
        {"answer": "想", "hide": [], "show": [], "behave": [], "feedback": "耳畔只有紛亂的念頭，鐘聲並沒有出現。", "solves": false},
        {"answer": "休", "hide": [], "show": [], "behave": [], "feedback": "一切聲音都休止了，霧牆文風不動。", "solves": false}
      ],
      "tips": ["鐘聲尚未響徹，你缺少的是代表聲響的那個字。", "還記得第一句換下來的那個黑夜之字嗎？試著將它拆開看看。"]
    },
    {
      "text": "古鐘□",
      "row": 19,
      "col": 40,
      "vertical": false,
      "swap": false,
      "start": "",
      "options": [
        {
          "answer": "鳴",
          "hide": [[22, 42]],
          "show": [
            {"char": "盪", "row": 22, "col": 42, "color": [1.0, 0.84, 0.28]}
          ],
          "behave": [],
          "feedback": "古鐘轟然震盪，最後一道霧幕退散，去敲響它吧！",
          "solves": true
        },
        {"answer": "眠", "hide": [], "show": [], "behave": [], "feedback": "古鐘依然沉睡在霧中，沒有發出半點聲響。", "solves": false},
        {"answer": "忘", "hide": [], "show": [], "behave": [], "feedback": "被遺忘的鐘不會響起，再換個字試試。", "solves": false}
      ],
      "tips": ["有了聲響之後，還要讓古鐘真正發出響徹雲霧的叫聲。", "開口的飛禽代表啼聲；回到影廊讓黑影沉睡，北邊小龕裡藏著牠。"]
    }
  ],
  "hints": [
    {"text": "字可換可拆", "row": 7, "col": 2, "vertical": false},
    {"text": "彼岸石可填", "row": 14, "col": 17, "vertical": false},
    {"text": "推石可回前庭", "row": 14, "col": 34, "vertical": false},
    {"text": "橋回鐘樓借光", "row": 24, "col": 24, "vertical": false}
  ],
  "recipes": [
    ["日", "月", "明"],
    ["日", "音", "暗"],
    ["立", "日", "音"],
    ["目", "民", "眠"],
    ["人", "木", "休"],
    ["心", "白", "怕"],
    ["亡", "心", "忘"],
    ["門", "口", "問"],
    ["門", "心", "悶"],
    ["門", "才", "閉"],
    ["門", "月", "閒"],
    ["口", "鳥", "鳴"],
    ["木", "目", "相"],
    ["相", "心", "想"]
  ],
  "goal": {"char": "鐘", "color": [1.0, 0.82, 0.24]},
  "clear": {"title": "恭喜通關第三關！", "sub": "古鐘響徹濃霧，門後傳來落雨聲。", "button": "推開第三扇門"},
  "walkthrough": [
    ["talk", "1"],
    ["pick", 17, 4],
    ["pick", 13, 3],
    ["combine", "相", "心"],
    ["pick", 8, 2],
    ["split", "閒"],
    ["pick", 11, 2],
    ["combine", "日", "月"],
    ["swap", 0, "明"],
    ["save", 8, 15],
    ["talk", "2"],
    ["give", "2", "想"],
    ["pick", 13, 3],
    ["pick", 13, 6],
    ["pick", 9, 17],
    ["pick", 6, 17],
    ["combine", "門", "口"],
    ["swap", 1, "問"],
    ["combine", "亡", "心"],
    ["swap", 1, "忘"],
    ["pick", 2, 22],
    ["pick", 6, 17],
    ["combine", "口", "鳥"],
    ["pick", 13, 3],
    ["combine", "心", "白"],
    ["swap", 1, "怕"],
    ["save", 7, 31],
    ["push", 13, 32, "A", 2],
    ["push", 13, 34, "A", 5],
    ["swap", 2, "暗"],
    ["pick", 3, 37],
    ["pick", 13, 3],
    ["split", "問"],
    ["combine", "門", "心"],
    ["swap", 0, "悶"],
    ["swap", 2, "明"],
    ["save", 17, 31],
    ["attack", 23, 30, "眠"],
    ["push", 20, 25, "W", 2],
    ["push", 22, 25, "W", 5],
    ["swap", 2, "閉"],
    ["swap", 3, "明"],
    ["split", "暗"],
    ["fill", 4, "音"],
    ["fill", 5, "鳴"],
    ["goal"]
  ]
}
```
<<DONE>>