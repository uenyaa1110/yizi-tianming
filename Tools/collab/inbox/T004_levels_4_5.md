You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T004_levels_4_5 ===
# T004 設計第四、五關（交出可直接匯入的 JSON）

你上次的關卡審查很準確，這次由你擔任關卡設計。請先只讀 Tools/ue_scripts/build_levels.py（MAP2、MAP3 的寫法）
與 Tools/ue_scripts/build_base.py（規則）。不要修改專案檔案，不要操作 UE。

## 劇情定位
遊戲名是《醒來前的三扇門》。第三關敲響「鐘」之後，夢還沒醒：第四、五關是「門後」的兩段路，標題格式「門後・○○」。
第四關難度比第三關略高，主打新的場景與推石解謎；第五關是最終關，綜合所有要素，但不能靠手速。
場景請和前兩關（森林、霧與深淵）明顯不同，用彩色的字構成地形。全部原創，不要照搬任何現有遊戲。

## 現有規則（只能用這些，不能要求新機關）
- 走格子；提示字可走過；站在「□」上按空白鍵填字；背包 4 格；兩字合成。
- 石：可推；推進 fill 格（水類）或 hazard 格（深淵類）會兩者一起消失變平地；不能推上 block、別顆石、怪物、拾取字、□。
- block 擋路；fill 擋路；hazard 踩到即失敗；blink 每隔幾秒整批亮滅，亮時踩到即失敗；怪物碰到即失敗。
- 怪物：dir [欄,列] 為巡邏方向，遇障礙折返；[0,0] 為追蹤型，4 格內才追。玩家速度約是怪物的 4 倍。
- 填對 □ 可以：隱藏指定的地形格、顯示指定的地面字、移除指定怪物。所有 □ 填完，目標字才出現；站上去按空白鍵過關。
- 失敗會整關重來，所以：每關怪物最多 3 隻，追蹤型最多 1 隻；危險路段至少 2 格寬；不可有長距離折返。
- 每關 2～3 個 □，每個 □ 的字都要合成得到。合成式必須是真實的繁體字組合，且不可與既有衝突：
  日月明 人木休 女子好 門口問 相心想 火火炎 木喬橋 金童鐘 木木林（可重複使用，但每關至少一個新合成式）。

## 地圖規格
- rows：等長字串，每字元一格；列數 11～14，欄數 28～40；最外圈全部是 block。
- "." 空地、"@" 玩家起點（一個）、"G" 目標位置（一個，空地上）。其他字元自訂，放在 legend／pickups／monsters。
- 畫面一次看得到 24 欄 × 約 8 列。開場要看得到第一句提示（玩家起點上下 4 列內）。
- 句子每字佔一格，所在格子在 rows 裡必須全是 "."，且不可與 @、G、拾取字、石頭、怪物路線重疊。

## 防卡死（重要）
請實際寫程式用 BFS 驗證（玩家位置＋石頭位置），確認：
1. 依序解謎可以從起點走到 G；解謎前，被擋的區域真的到不了。
2. 拾取字與 □ 都走得到，背包不會爆。
3. 需要推石的地方，石頭數量至少比需要的多 1 顆，或推錯仍有備用路線。

## 交出內容
輸出檔只放一個 ```json 區塊（UTF-8，合法 JSON，不可有註解），區塊後最後一行是 <<DONE>>。格式：
{
 "levels": [
  {"id": 4, "title": "門後・○○", "intro": "一句目標提示（20 字內）", "bg": [r,g,b],
   "rows": ["...", "..."],
   "legend": {"T": {"layer": "block|fill|push|hazard|blink|decor", "char": "樹", "color": [r,g,b]}},
   "pickups": {"a": "字"},
   "monsters": {">": {"char": "字", "color": [r,g,b], "dir": [1,0]}},
   "goal": {"char": "字", "color": [r,g,b]},
   "blanks": [{"text": "含一個□的句子", "row": 1, "col": 2, "vertical": false, "answer": "字",
     "hide": [[列,欄]], "show": [{"char": "字", "row": 1, "col": 2, "color": [r,g,b]}], "remove_monsters": [[起始列,起始欄]],
     "feedback": "填對後的一句話"}],
   "hints": [{"text": "不含□的提示句", "row": 1, "col": 2, "vertical": false}],
   "recipes": [["左","右","合成字"]],
   "monster_interval": 0.6, "blink_interval": 1.8,
   "fail": {"monster": "句子", "blink": "句子", "hazard": "句子"},
   "clear": {"title": "標題", "sub": "一句話", "button": "按鈕文字"},
   "solution": ["逐步解法"]},
  {"id": 5, ...}
 ],
 "level3_clear_sub": "第三關過關句（鐘響了但夢還沒醒）",
 "ending_body": "結局四行文字，用 \n 分行，銜接第五關的目標"
}
顏色是 0～1 的線性色彩（linear RGB，會顯得比 sRGB 亮），背景請接近黑（每項 0.02 以下），地形字飽和、可辨識，提示與拾取字的顏色由程式決定。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T004_levels_4_5.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
