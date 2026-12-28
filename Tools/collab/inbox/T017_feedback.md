You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T017_feedback ===
玩家試玩後給了四點回饋，這次由你負責「美術＋手感設計＋文案」，Claude 負責做進 UE 和測試。請實際產出圖檔與數值。

玩家回饋：
1. 主角「我」再顯眼一點，頭上可以有個小小的提示。
2. 移動判定希望更順。
3. 「燈」字靠近時要凸顯得更明顯。
4. 拿著（選中）的字要更明顯，多做一格顯示目前選中的字。

現況（1920x1080 畫布）：
- 地圖每格 80x80，全由漢字組成，字級 52，底色近黑(深靛宣紙)；有答案的句子是米黃色紙條配墨字；牆灰紫、樹綠、水藍、燈暖黃。
- 主角是白色「我」字，字級 54，放在一塊近黑的小方塊上（約 72x76），很容易和旁邊的字混在一起。
- 站在可互動處時，主角右上方會跳出金色小標籤「空白鍵」，此時頭頂標記會自動隱藏。
- 下方工具列：y=830~1080 是半透明黑條；8 個字格從 x=588 開始，每格 88 寬、間距 94、y=860~948；右邊 x=1719~1905、y=875~935 是「解答」按鈕；最下面 y=1020 是一行按鍵說明(置中，約 x=560~1360)。左邊 x=40~560 是空的。
- 移動規則：按一下走一格；按住會連續走。每格時間目前 0.11 秒，之後會加滑動動畫。

請交付：
A. 圖檔（PNG，RGBA 透明背景，不含任何文字），存到 Tools/collab/outbox/art3/ ：
  - glow.png 256x256：純白的柔和圓形光暈，中心 alpha 高、邊緣平滑歸零（遊戲內會再上色，主角光圈與燈光共用）。
  - marker.png 64x64：主角頭頂的小標記，舊金色，小而清楚，帶一點毛筆或印章的味道，指向下方，深色背景上要看得清楚。
  - hand_slot.png 256x256：「選中的字」的大字格，和現有 SourceArt/Art/slot.png 同一套風格但更醒目（舊金邊框），中央留深色平整的空間放一個大字。
B. 數值，存成 Tools/collab/outbox/T017_feel.json （純 JSON，不要註解），欄位與單位照抄，自己決定數字與顏色（RGBA 皆為 0~1 線性色）：
  {"player":{"tile":[r,g,b,a],"text":[r,g,b,a],"halo_color":[r,g,b,a],"halo_size":px,"marker_size":px,"marker_gap":標記底部到主角方塊頂端的px,"bob_px":上下浮動px,"bob_period":秒},
   "lamp":{"color":[r,g,b,a],"size":光暈直徑px,"idle_opacity":0~1,"near_opacity":0~1,"near_radius":px完全亮起的距離,"far_radius":px開始變亮的距離,"char_scale":靠近時燈字放大倍率,"fade_speed":每秒趨近速度},
   "hand":{"x":左上角,"y":左上角,"size":px,"font":字級,"text":[r,g,b,a],"label":"格子旁的短標籤，6字內","label_x":中心x,"label_y":中心y,"label_font":字級,"empty_opacity":沒選字時整格透明度},
   "move":{"step_seconds":按住時每格秒數,"first_repeat_seconds":按下後多久才開始連走}}
  注意：主角方塊不要和米黃紙條、任何字的顏色混淆；燈不要亮到讓旁邊的字看不清楚；選字格要在畫面左下空白區並避開其他元件。
C. Tools/collab/outbox/T017_feedback.md ：(1) 每個數值的簡短理由；(2) 你對這四點手感的檢查清單，至少 8 條，寫成「怎麼操作 → 應該看到什麼」，要特別想到容易出錯的情況（轉彎、點按、按住撞牆、切換視窗、受傷重生、推石頭）；(3) 0.9.1 版更新說明，繁體中文，給玩家看，4~5 條，每條一句白話。

=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T017_feedback.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
