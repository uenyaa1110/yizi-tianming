You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T014_music ===
# T014 背景音樂作曲（交出可合成的樂譜 JSON）

請擔任《一字天明》的作曲。遊戲：在夢裡，世界由漢字構成；深色水墨畫面，安靜的解謎，最後在晨光中醒來。
我會用程式把你的樂譜合成成音檔，所以請把旋律、和聲、低音、節奏都寫成音符資料。全部原創，不要引用或模仿任何現有曲子。
不要修改專案檔案，不要操作 UE。

## 六首曲子（每首都會無縫循環播放很久，要耐聽、留白多、不能吵、不能洗腦）
1. menu：主畫面與結局。遊戲主題動機第一次出現，近黑的夜、漂浮的字，孤單但溫柔。
2. room：第一關「無光之室」。最空、最暗，像在黑暗裡摸索，後半段透進一點光。
3. river：第二關「林水之間」。流動、有一點好奇心，撥弦為主。
4. fog：第三關「霧裡鐘語」和「未醒的鐘樓」。神秘、不安但不恐怖，有遠處的鐘。
5. rain：第四關「雨落朱廊」。雨天的庭院，節奏稍明顯，像雨點，略帶趣味。
6. tower：第五關「鏡塔破曉」。最後的攀升，主題動機完整回來，逐漸明亮。

每首 24～32 小節、60～100 秒。六首共用一個 4～6 個音的主題動機，用不同方式變化。以五聲音階或調式為主，帶東方感但不要刻板。

## 可用音色（inst）
pad（柔和長音）、pluck（像古箏／琵琶的撥弦）、piano（柔音鋼琴）、flute（像簫的氣音）、bell（玻璃鐘／鐘琴）、gong（遠處大鐘，低沉長尾）、bass（柔和低音）、wood（木魚般的輕敲，midi 表示音高）。
環境聲（ambience，整首持續，不用寫音符）：wind、rain、water、none，附音量 0～1。

## 規則
- notes 的格式是 [起始拍, 長度拍, midi, 力度0~1]，起始拍從 0 開始，用 4/4 拍，允許小數。
- 每首 3～5 個層；同時發聲的音不要超過 8 個。pad 的和弦請拆成多個音符。
- 旋律要有呼吸：至少四成的小節旋律休息。不要整首機械式重複同一小節。
- 結尾要能自然接回開頭（和聲與密度都要銜接，最後一小節不要放大終止）。
- 音域：旋律 midi 60～88，pad 48～76，bass 33～50，gong 36～55。
- vol 是該層相對音量 0～1。pan 是 -1～1。
- 請用程式檢查：音符都在 bars×4 拍以內、沒有音符落在音域外、同時發聲數、每小節旋律密度，以及強拍上沒有刺耳的半音衝突。

輸出檔只放一個 ```json 區塊（合法 JSON，無註解），區塊後最後一行是 <<DONE>>：
{"motif": "用一句話說明主題動機",
 "tracks": [{"id": "menu", "bpm": 60, "bars": 24, "key": "說明", "mood": "一句話", "ambience": {"type": "wind", "vol": 0.2}, "reverb": 0.4,
   "layers": [{"inst": "pad", "vol": 0.5, "pan": 0.0, "notes": [[0, 8, 50, 0.5]]}]}]}


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T014_music.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
