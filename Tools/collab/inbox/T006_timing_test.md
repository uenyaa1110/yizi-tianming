You are Gemini, working as a sub-agent for Claude on the UE5.6 game project "醒來前的三扇門" (an original Traditional-Chinese 2D grid puzzle game built purely with UMG widgets).
Claude is the lead: Claude alone edits the Unreal project (it has the Unreal Editor MCP; you do not). Your job is the task below only: design, writing and review, returned as a file.

Game summary:
- Player is the character 「我」 on a black canvas, moves 80px per step with WASD, picks up characters with Space into a 4-slot inventory, clicks two slots to combine characters by recipe, fills the combined character into a blank (□) in a hint sentence to change the scene and open the door 「門」.
- Screen 1920x1080. Play area: X 550..1430, Y 260..660 (walls at X=472/1508, Y=160/800). Grid step 80px, player start (950,500).
- Recipes: 日+月=明 (level 1), 人+木=休, 女+子=好 (level 2), 門+口=問, 相+心=想 (level 3).
- Inspired by the genre of character-based text-world puzzles (the doc cites 《文字遊戲》 as inspiration), but every level, sentence and story here must be original — never copy another game's levels, lines or story.
- Tone: dreamlike, quiet; the player is someone trying to wake up through three doors.

Be concrete: when asked for layouts, give exact widget names, texts, colors (RGBA 0-1), font sizes and X/Y positions on the 80px grid, as a table or JSON.


=== TASK T006_timing_test ===
# T006 第二、四、五關時間模擬測試（測試員）

這些是目前實際做進遊戲的版本。只讀，不要修改專案檔案，不要操作 UE。
- 第二關：Tools/ue_scripts/build_levels.py 的 MAP2 與 level2()
- 第四、五關：Tools/ue_scripts/data/levels_4_5.json，解法在 Tools/ue_scripts/data/solutions.json
- 規則：Tools/ue_scripts/build_base.py（怪物移動、追蹤、碰撞、火焰亮滅）

請寫程式模擬「有時間的」遊玩，不只是能不能走到：
- 怪物依 MonsterInterval 走格；blink 依 BlinkInterval 亮滅；追蹤型在 ChaseRange 內才追。
- 模擬兩種玩家：熟手每格 0.15 秒；新手每格 0.35 秒，且每次撿字、合成、填字各停 2 秒。
- 新手照 solutions.json 的順序走最短路，不主動閃怪，只在下一格有怪物或亮著的 blink 時等待。
- 怪物起始時間隨機偏移，每關每種玩家至少跑 200 次。

交出（全文不超過 60 行）：
1. 表格：每關 × 兩種玩家的過關率、平均時間、最常死的座標（列, 欄）與死因。
2. 新手過關率低於 60% 的關卡，給最多 3 項具體修改（座標或數值），並附修改後重跑的過關率。
3. 發現的任何卡死、規則不一致或錯誤。沒有就寫「沒有發現」。
第二關沒有現成解法，請自行求解順序。結果必須來自實際執行的模擬，若無法執行程式請直接寫明，不要估算。


=== OUTPUT RULES ===
Write your complete answer (Traditional Chinese for player-facing text) to this file, using your file-writing tool:
C:\Users\user\Documents\Unreal Projects\The_word_game\Tools\collab\outbox\T006_timing_test.md
The very last line of the file must be exactly: <<DONE>>
Do not modify any other file in the project.
