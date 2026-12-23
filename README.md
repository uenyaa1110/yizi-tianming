# 一字天明

> 在夢裡改一個字，直到天明。

原創的繁體中文文字解謎遊戲。世界由漢字構成：牆寫成「牆」，水寫成「水」。撿字、合成、拆字，把字填進句子裡，周圍的夢境就會跟著改變。

以 Unreal Engine 5.6 製作，全部使用 UMG 與 Blueprint。

## 下載遊玩

到右側的 **Releases** 下載 `Yizi-Tianming-Windows.zip`，解壓縮後執行 `The_word_game.exe`。

- 需要 64 位元的 Windows 10 或 11，支援 DirectX 11 的顯示卡。
- 遊戲沒有數位簽章，Windows 可能會出現「已保護您的電腦」。確認檔案是從這裡下載的，再按「其他資訊」→「仍要執行」。

## 關卡

| 關卡 | 主要玩法 |
|---|---|
| 一、無光之室 | 拆字：把合好的字拆成兩半，重新配對 |
| 二、林水之間 | 一個空格有多種答案，會改變路線 |
| 三、霧裡鐘語 | 改句子：換掉一個字，世界跟著變 |
| 四、雨落朱廊 | 推字合體：把地上的字推去相撞 |
| 五、鏡塔破曉 | 借字：填進去的字可以再拿回來 |
| 字境旅程：未醒的鐘樓 | 獨立章節，大地圖與人物劇情 |

## 操作

| 按鍵 | 功能 |
|---|---|
| WASD／方向鍵 | 移動、推動石頭和木塊字 |
| 空白鍵 | 撿字、填字、對話、存檔 |
| 1–8／滑鼠 | 選字；依序點兩個字會合成 |
| X | 拆字 |
| B | 背包 |
| H | 提示 |
| T | 看解答（同一題停留兩分鐘後開放） |
| R | 推動過的東西歸位 |
| P／Esc | 暫停 |

## 開啟專案

用 Unreal Engine 5.6 開啟 `The_word_game.uproject`，主地圖是 `/Game/L_Game`。

| 資料夾 | 內容 |
|---|---|
| `Content/` | 遊戲資產與 Blueprint |
| `SourceArt/` | 美術原圖、字體、音效原檔 |
| `Plugins/WordGameTools/` | 編輯器用的小工具（遊戲本身不需要） |
| `Tools/ue_scripts/` | 產生關卡與介面的 Python 程式；關卡資料在 `data/` |
| `Tools/audio/` | 音樂樂譜與合成程式 |
| `Tools/collab/` | 與 AI 協作的任務與交件紀錄 |

`verify_stage.py` 和 `verify_lazy.py` 會窮舉每一關的填字順序，確認不會卡死。

## 製作

由作者企劃、試玩與決定方向；程式、關卡、文字、美術與音樂由 AI 協助製作（Claude、Gemini）。

- 中文字體：匯文正楷（TerryWang／特里王），英數字：OpenDyslexic 3（Abbie Gonzalez，SIL OFL 1.1），合併自 [DyslexicKai Mono](https://github.com/DraftingDreamer/FontDyslexicKai)。授權全文見 `SourceArt/Fonts/Huiwen/LICENSE.txt`。
- 音樂與音效全部由程式合成，沒有使用取樣素材。

靈感來自以漢字構成世界的文字解謎類型，關卡、謎題與劇情皆為原創。
