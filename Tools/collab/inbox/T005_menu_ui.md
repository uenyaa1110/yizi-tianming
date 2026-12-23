You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T005_menu_ui ===
# T005 主選單、選關頁、結局頁版面（交出 JSON）

遊戲《醒來前的三扇門》：黑夢、漢字、安靜的解謎氛圍。共五關：第一扇門、第二扇門・林與河、第三扇門・霧中鐘聲、門後（第四關）、門後（第五關）。
不要修改專案檔案，不要操作 UE，不需要圖片素材：只能用純色矩形、文字、按鈕。字體是楷體。

請設計三個畫面，畫布 1920×1080，座標是元素中心點，顏色是 0～1 的線性 RGBA：
1. 主選單：標題＋四個按鈕（開始遊戲、選擇關卡、遊戲介紹、關閉遊戲）。目前是白色大方塊按鈕，太笨重，請改得細緻。
   可用裝飾：散落在背景的極淡單字（最多 14 個，不可壓到標題或按鈕）、細線。
2. 選關頁：標題「選擇關卡」、五張關卡卡片（每張一個代表字：明、燈、鐘、第四關「肆」、第五關「伍」，加下方關卡名）、返回按鈕。
   未解鎖的卡片顯示「鎖」並變暗、不能點。
3. 結局頁：標題、內文四行、兩個按鈕（返回主選單、關閉遊戲）。玩家反映按鈕太大，請明顯縮小。

輸出檔只放一個 ```json 區塊（合法 JSON，無註解），區塊後最後一行是 <<DONE>>。格式：
{"menu": {"bg": [r,g,b,a],
   "title": {"pos": [x,y], "font": 88, "color": [r,g,b,a]},
   "subtitle": {"text": "一句副標", "pos": [x,y], "font": 26, "color": [r,g,b,a]},
   "button": {"size": [w,h], "font": 30, "bg": [r,g,b,a], "fg": [r,g,b,a]},
   "button_pos": {"start": [x,y], "select": [x,y], "guide": [x,y], "quit": [x,y]},
   "scatter": [{"char": "字", "pos": [x,y], "font": 60, "color": [r,g,b,a]}],
   "lines": [{"pos": [x,y], "size": [w,h], "color": [r,g,b,a]}]},
 "select": {"bg": [...], "title": {"pos": [x,y], "font": 60, "color": [...]},
   "card": {"size": [w,h], "bg": [...], "fg": [...], "char_font": 80, "name_font": 24, "name_color": [...], "name_offset_y": 130},
   "locked": {"bg": [...], "fg": [...], "name_color": [...]},
   "card_pos": [[x,y],[x,y],[x,y],[x,y],[x,y]],
   "back": {"pos": [x,y], "size": [w,h], "font": 26, "bg": [...], "fg": [...]}, "lines": []},
 "ending": {"title": {"pos": [x,y], "font": 72, "color": [...]}, "body": {"pos": [x,y], "font": 32, "color": [...]},
   "button": {"size": [w,h], "font": 24, "bg": [...], "fg": [...]}, "menu_pos": [x,y], "quit_pos": [x,y], "lines": []}}


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T005_menu_ui.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
