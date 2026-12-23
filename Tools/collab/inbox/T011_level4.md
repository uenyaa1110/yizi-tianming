You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T011_level4 ===
# 新版關卡設計（共同規格）

玩家覺得舊的五關太短、太單調：找字、合成、填空，答案只有一個，不用思考。請重新設計，讓第一次玩的人每關花 3～6 分鐘，
時間要花在「想」，不是花在走路。每關有一個主玩法，用「教學 → 變化 → 綜合」三段展開，最後一題要讓人有恍然大悟的感覺。
全部原創，不要照搬任何現有遊戲的地圖、謎題或句子。不要修改專案檔案，不要操作 UE。舊規則與本文衝突時，以本文為準。

## 地圖
- 不規則形狀（不可以是一長條或單一矩形），有岔路和可回頭的路，3～4 個小區域。
- rows：等長字串，20～32 列 × 34～48 欄。虛空用半形空格；可走區域必須被 block 完全包圍，不可直接碰到虛空（上下左右）。
- 非空格格子總數 450～900，其中 block 不超過 420。畫面一次看到 24 欄 × 約 8 列，起點附近要看得到第一句提示。
- "." 空地、"@" 起點、"G" 目標、"C" 存檔碑（2～3 個，每個新區域入口附近）。其他字元自訂，同一字元不可重複用於不同類別。

## 規則（只能用這些）
- 走格子；空白鍵與相鄰或腳下的東西互動。背包 24 格。兩字合成；**每個合成字都能拆回兩個部件**（recipes 反過來）。
- 拾取字：infinite=true 可無限採集，false 只能撿一次。
- □：站上去，選字後按空白鍵。只接受 options 裡的字，填入後字會消耗，不能拿回（除非是 swap）。
- swap 空格（改句子）：句子裡有一個可替換的字。站上去、選字、按空白鍵，就把兩個字「交換」：原本的字回到背包，世界跟著改變。可以反覆交換，效果會還原再套用新的。
- 石：推進 fill 會填平。玩家可隨時按 R 把所有石頭（包括用掉的）放回原位，已填平的格子保留。
  所以只有「設計成用石頭填」的格子才用 fill；要靠字才能過的水、霧、深淵，一律用 block（字照樣寫「水」「霧」）。石頭不要放在寬度 1 的通道裡。
- hazard：踩到扣一顆心，不會前進。怪物碰到扣一顆心。三顆心用完回到存檔碑，進度保留。
- 怪物：dir [欄,列] 巡邏、[0,0] 追蹤（4 格內）。選取 weak 裡的字、在相鄰格按空白鍵可永久擊退（字不消耗）。
- NPC：對話、可選的任務（want 收下一個字、give 給一個字）、可改變地形。
- 填對空格可以 hide 地形格、show 地面字，也可以用 behave 改變怪物行為：chase 追、flee 躲、still 不動、sleep 不動且碰到也不受傷。

## 絕對不能卡死
- 一個字如果可能被別的地方用掉，就必須能再取得（infinite，或拆字、交換可拿回）。不能有任何填法會讓玩家永遠過不了關。
- 每個 □ 在解開前，它後面的區域必須真的到不了；所有 □（含 swap）都要是主線必經，或明確有額外獎勵。
- 合成式必須是真實存在的繁體字組合，同一對部件只能有一個結果。用字以常見字為主。
- 所有句子要通順、有意思，答案能從字義推理出來，不能靠亂猜。除了答案，再安排 2～4 個「合成得出來但用錯地方」的干擾字。

## 必做驗證
請寫程式驗證：(1) 逐步重播 walkthrough；(2) 窮舉所有填法順序，確認任何狀態都還能過關；(3) 解題前後可到達的範圍。

## 交出內容
輸出檔只放一個 ```json 區塊（合法 JSON，無註解），區塊後最後一行是 <<DONE>>：
{
 "level": 1, "title": "關名", "intro": "目標提示（24 字內）",
 "prologue": ["2～3 頁，每頁 40 字內"], "epilogue": ["2～3 頁，銜接下一關"],
 "rows": ["..."],
 "regions": [{"name": "區域名", "rect": [列起,欄起,列迄,欄迄], "art": "region1|region2|region3|region4"}],
 "legend": {"T": {"layer": "block|fill|push|hazard|decor", "char": "樹", "color": [r,g,b]}},
 "pickups": {"a": {"char": "木", "infinite": true}},
 "monsters": {"w": {"char": "狼", "color": [r,g,b], "dir": [1,0], "weak": ["火"], "drop": ""}},
 "npcs": {"1": {"char": "翁", "name": "名字", "color": [r,g,b], "portrait": "", "talk": ["..."], "want": "", "give": "", "thanks": [], "after": ["..."], "hide": [], "show": []}},
 "blanks": [{"text": "含一個□的句子", "row": 1, "col": 2, "vertical": false, "swap": false, "start": "",
    "options": [{"answer": "字", "hide": [[列,欄]], "show": [{"char":"字","row":1,"col":2,"color":[r,g,b]}], "behave": [{"monster": [起始列,起始欄], "mode": "flee"}], "feedback": "一句話", "solves": true}],
    "tips": ["含蓄的提示", "直接一點的提示（仍不要說出答案的字）"]}],
 "hints": [{"text": "場景裡的提示句", "row": 1, "col": 2, "vertical": false}],
 "recipes": [["左","右","合成字"]],
 "goal": {"char": "字", "color": [r,g,b]},
 "clear": {"title": "恭喜通關第N關！", "sub": "一句話", "button": "按鈕文字"},
 "walkthrough": [["pick",列,欄],["combine","左","右"],["split","字"],["push",列,欄,"D",次數],["fill",第幾個空格,"字"],["swap",第幾個空格,"字"],["talk","1"],["give","1","字"],["attack",怪物起始列,欄,"字"],["save",列,欄],["goal"]]
}
補充：
- swap 空格的 start 是一開始就在句子裡的字，它也必須是 options 之一（solves 設 false），hide/show/behave 寫「這個字在句子裡時」的狀態。非 swap 的 start 留空字串。
- 句子每字佔一格，該格在 rows 必須是 "."，不可與任何東西或 hide/show 的格子重疊。show 的字只是地面裝飾，可以走過，通常放在被 hide 的格子上。
- hide 只能是 block、fill、hazard 的格子。同一格不要被兩個不同的 swap 空格控制。
- walkthrough 的 push 是「站在(列,欄)往 W/A/S/D 走幾步」。
- art 可用：region1 村落屋舍、region2 森林、region3 水邊、region4 遺跡。portrait 可用 npc1 老擺渡人、npc2 年輕女子、npc3 石匠、npc4 提燈孩童、npc5 蒙面守門人；不合適就留空字串。
- 顏色是 0～1 線性 RGB，飽和、可辨識。文字不要用「～」。

# 本次任務：第四關「朱廊雨庭」，主玩法是「推字合體」

磚牆朱廊、水池、下著雨的庭院，目標字是「晴」。前三關玩家已學會合成、拆字、一空多解、改句子。

## 這一關的新規則：字塊
- legend 可用新的 layer："word"。字塊佔一格、會擋路，玩家朝它走就能推（跟石頭一樣一次推一格，不能拉），**不能撿進背包**。
- 把字塊推向另一個字塊：若兩字在 recipes 裡，被撞的那塊就變成合成字，推的那塊消失，玩家前進一格。合成後還能繼續推、繼續合成（例如 三個部件連續合成）。不在 recipes 裡就推不動。
- 字塊不能推進 block、fill、hazard、石、怪物、拾取字、NPC、碑、句子裡的一般 □。
- blanks 可加 "push": true：這種 □ 只接受「推進去」的字塊，不能從背包填。字塊推到 □ 上，若是 options 的答案就填入，否則推不動。
- 按 R：所有字塊和石頭回到原位、恢復原來的字（包括已經用掉的）。已解開的 □ 保持解開。所以推錯不會卡死，但每個謎題都必須能「從原位開始」解開。
- 重新讀取存檔時，字塊也會回到原位。

## 設計要求
- 5～6 個 □，其中 3～4 個是 push，其餘用背包、拆字或 swap，讓兩種思考交錯。
- 每個推字房間：可走範圍 25～45 格，字塊最多 4 個，其中可有 1 個干擾字塊。房間要有內牆或柱子，讓「推的方向與先後順序」成為謎題，不能一路直推就解開；但解法不要超過 25 步推動。
- 第一個推字房間很簡單，只教一件事；第二個要考慮順序；最後一個要連續合成兩次（三個部件變一個字），或必須先繞路改變方向。
- 字塊不要放在寬度 1 的通道，也不要貼著通往其他區域的唯一出入口，避免推了擋住自己出不去（按 R 可救，但不要讓玩家常常需要）。
- 至少 9 個合成式，其中 2 個以上靠拆字取得部件。怪物最多 2 隻（追蹤型最多 1 隻），不要放在推字房間裡。
- 1～2 位 NPC，其中一位用對話教推字。
- walkthrough 的推動一樣用 ["push",列,欄,"方向",步數]；推字進 □ 不用另外寫 fill。每次換方向就寫一步 push，(列,欄) 是玩家站的位置。
- 這一關請額外驗證：用搜尋程式（玩家位置＋所有字塊位置與字）確認每個推字房間從原位可解，並在 walkthrough 使用你找到的解。
- 結尾：雨停天晴，遠方出現一座鏡子般的高塔。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T011_level4.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
