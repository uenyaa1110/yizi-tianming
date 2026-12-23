You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T012_identity ===
# T012 新遊戲名稱、關卡名稱與主畫面

玩家（也是製作人）的意見：
- 遊戲名《醒來前的三扇門》要換，因為現在的玩法跟「門」沒有關係。
- 不喜歡目前主畫面那張三扇門的水墨背景。他喜歡更早的版本：近黑的背景上，散落幾個很淡的字，覺得很酷。

現在的遊戲：在夢裡，世界由漢字構成。玩家撿字、合成、拆字、改句子、推字、借字；改一個字，世界就跟著變。最後在晨光中醒來。
五關依序是：黑暗的房間（拆字）、林與河（一空多解）、霧中鐘聲（改句子）、朱廊雨庭（推字合體）、曙光鏡塔（借字）。另有獨立章節「字境旅程：未醒的鐘樓」。
只讀，不要修改專案檔案，不要操作 UE。

請交出一個 ```json 區塊（合法 JSON，無註解），區塊後最後一行是 <<DONE>>：
{
 "names": [{"name": "遊戲名", "why": "一句理由"}],
 "subtitle": "主畫面副標（16 字內）",
 "level_names": ["第一關名", "第二關名", "第三關名", "第四關名", "第五關名"],
 "intro_body": "遊戲介紹頁的內文，4 行，用 \n 分行，每行 30 字內，不要提到三扇門",
 "menu": {
   "bg": [r,g,b,1],
   "scatter": [{"char": "字", "pos": [x,y], "font": 60, "color": [r,g,b,a], "drift": 12, "period": 9}],
   "title": {"pos": [x,y], "font": 96, "color": [r,g,b,a]},
   "subtitle": {"pos": [x,y], "font": 26, "color": [r,g,b,a]},
   "button": {"size": [w,h], "font": 27, "bg": [r,g,b,a], "fg": [r,g,b,a]},
   "button_pos": {"start": [x,y], "select": [x,y], "rpg": [x,y], "guide": [x,y], "quit": [x,y]},
   "lines": [{"pos": [x,y], "size": [w,h], "color": [r,g,b,a]}]
 }
}
要求：
- names 給 6 個，依推薦順序。好記、好唸、2～6 個字，能讓人聯想到「文字」與「夢」或「改一個字就改變世界」。不要跟知名遊戲、小說同名，不要包含「文字遊戲」四個字。
- 關名不要用「第幾扇門」，2～5 個字，彼此像同一個系列。
- 主畫面：畫布 1920×1080，座標是中心點，顏色是 0～1 線性 RGBA（linear，看起來會比 sRGB 亮很多，極淡的字大約在 0.01～0.05）。
  延續「近黑背景＋散落淡字」，做得更有層次：24～32 個字，分成遠、中、近三種大小（約 40～220）與明暗；選字要呼應遊戲內容，可以讓能合成的兩個字彼此靠近（例如「日」「月」）。
  drift 是上下漂浮的像素（4～24），period 是週期秒數（6～16），程式會讓它們緩慢漂浮和明滅。
  不可壓到標題、副標、按鈕（按鈕寬約 270、高約 56，五顆直排）。整體要安靜，不能雜亂。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T012_identity.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
