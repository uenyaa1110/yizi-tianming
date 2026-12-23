You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T011_level5 ===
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

# 本次任務：第五關「曙光鏡塔」，最終關，主玩法是「借字」

夜空、星、鏡子般的高塔，目標字是「晨」。玩家已學會合成、拆字、一空多解、改句子、推字合體。

## 這一關的新規則：借字
- blanks 可加 "borrow": true（同時寫 "swap": true）。start 可以是空字串（一開始是 □），也可以是一個字。
- 填進去之後，站上去、不選任何字、按空白鍵，就能把字**拿回來**，句子變回 □，效果立刻消失（被隱藏的地形會重新出現）。也可以選別的字直接交換。
- 所以同一個字可以輪流用在好幾個句子。最重要的字只給一個，玩家要想清楚順序：先放這裡通過，再想辦法從另一邊把它拿走。

## 也可以少量使用第四關的規則：字塊
- legend 的 layer "word"：佔一格、可推、不能撿。推向另一字塊，若在 recipes 裡就合成。blanks 加 "push": true 只接受推進去的字塊。按 R 全部回到原位、恢復原字（用掉的也會回來）。
- 本關最多 1 個推字房間：可走範圍 25～45 格，字塊最多 3 個，解法不超過 20 步推動，walkthrough 用 ["push",列,欄,"方向",步數]。

## 設計要求
- 6～7 個 □：3～4 個 borrow，1 個 push，其餘是一般 □ 或 swap（改句子）。
- 整關最重要的字（例如「光」或「橋」一類的字，請自己決定）只有一個，至少要借用 3 次。
- 最後一題綜合使用拆字和借字：必須把前面某句的字拿走、拆開，才能得到最後的答案。拿走之後，原本那條路關上也沒關係，因為已經到了對的那一側。
- 特別檢查：拿走字之後，玩家不會被關在沒有出路、又沒有任何可拿回或可填的句子的地方。你的窮舉程式要包含「拿回」這個動作。
- 至少 9 個合成式。怪物 2～3 隻（追蹤型最多 1 隻），用句子改變牠們的行為。難度靠思考，不靠手速。
- 1～2 位 NPC，情感要收尾：主角快要醒來了。
- walkthrough 新動作：["take",第幾個空格] 表示把字拿回來。
- 結尾：晨光照進鏡塔，主角準備睜開眼睛。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T011_level5.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
