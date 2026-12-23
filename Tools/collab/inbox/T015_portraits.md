You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T015_portraits ===
# T015 重畫五個人物頭像

上次（T008）因為圖片生成額度用完，npc1～npc5 是用程式畫的，和水墨背景不搭。製作人確定要重畫，請這次全部用圖片生成工具製作。
**不要用程式繪製代替。** 若額度還沒恢復，請不要硬做，直接在輸出檔寫一行 QUOTA 和預計恢復時間，最後一行 <<DONE>>。

風格要和 Tools/collab/outbox/art/ 裡的 region1～region4、title_bg 像同一位畫師：深色水墨、宣紙與礦物顏料質感、少量暗金色、安靜的夢境感。
全部原創，不要模仿特定作品或在世畫家，不要畫成真實存在的人。圖中不可有文字、簽名、印章、浮水印。

五張都是半身像，人物置中、臉部清楚、深色背景，邊緣自然暗下去，縮小到 220×220 還看得出是誰：
1. npc1：年老的擺渡人，斗笠、蓑衣、白鬚，眼神溫和。
2. npc2：年輕女子，深青綠衣裳、髮簪，手上一點微光，神情平靜。
3. npc3：沉默的石匠／樵夫，樸素短衣、頭巾，握著工具，粗獷可靠。
4. npc4：提燈的孩童，八九歲，紙燈籠的暖光照亮臉，有點睏。
5. npc5：蒙面的守鐘人，深色長袍，面目隱在陰影裡，神秘但不可怕。

輸出資料夾：Tools/collab/outbox/art2/，PNG，每張 640×640，檔名 npc1.png～npc5.png。先生成一張確認風格，再做其他四張，五張的光線、筆觸、構圖要一致。
完成後逐張看過，若有手指錯亂、五官扭曲、多餘文字就重做。輸出檔寫明每張的尺寸、製作方式、自評。最後一行 <<DONE>>。
除了 art2 資料夾和輸出檔，不要修改其他檔案。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T015_portraits.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
