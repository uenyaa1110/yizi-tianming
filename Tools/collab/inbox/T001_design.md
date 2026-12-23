You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T001_design ===
Produce a design document with 4 sections:
1. WBP_Intro text: a title (<=10 chars) and a 3-5 sentence intro (Traditional Chinese, <=150 chars) telling the player this is an original word-puzzle game inspired by character-combining text puzzles, and setting up the dream premise (you must pass three doors to wake up). Button label: 下一頁.
2. Level 2 (WBP_Level2) full spec. Pickup characters 人,木,女,子 on the field. Puzzle A: a guard character blocks the path to the door; combine 休 and fill it into a hint blank so the guard rests and steps aside. Puzzle B: use 好 in a second hint sentence to repair/open something (e.g. a broken bridge or a sad character). Both must be solved to reveal the door. Give: hint sentences with □ positions, every widget name, text, RGBA color, font size, X/Y on the 80px grid inside play area X 550..1430, Y 260..660 (player start 950,500), which items block movement (as invisible walls / blocked grid cells) before and after each puzzle, and the order of events after each correct fill. Keep it solvable and short (~2 min).
3. Level 3 (WBP_Level3) full spec, same format. Pickups 門,口,相,心. Stage 1: combine 問 and fill it to make a character answer with a clue; Stage 2: combine 想 and fill it to open the final door. Make sure pickups for stage 2 only appear or become reachable after stage 1.
4. WBP_Ending text: title + 3-4 line closing (waking up), buttons 返回主選單 / 關閉遊戲. Also give clear-popup titles for level 2 and level 3 (like 恭喜通關第一關！).
Return as Markdown with tables.

=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T001_design.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
