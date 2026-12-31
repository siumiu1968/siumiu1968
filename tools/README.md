# 如何更新這個個人頁

- `profile.json`：標題句子、數字、產品卡文案、開源作品、時間線、各段標題與工具清單。
- `build.py`：根據 `profile.json` 繪製 `assets/` 內的動畫 SVG（標題、各段標題、數字、開源作品卡、時間線、工具跑馬燈、結尾橫幅）。每張圖只嵌入用到的文字、圖示與插畫，不需要連接外部服務。

```bash
uv run --with fonttools --with brotli python tools/build.py <存放字體、圖示與插畫的資料夾>
uv run --with fonttools --with brotli python tools/build.py <存放字體、圖示與插畫的資料夾> en
```

第二行根據 `profile.en.json` 繪製英文版（檔名加上 `-en`），供 `README.en.md` 使用。頂部的語言切換按鈕（`lang-*.svg`）在第一行時一併繪製。

- 字體：Fredoka 與 Resource Han Rounded HK Heavy（SIL OFL 1.1，見 `assets/FONTS.md`）。
- 圖示：各產品的 App 圖示與 Aulama 品牌標誌。
- 插畫：aulama.org 首頁的場景插畫，裁切並壓縮後放在 `scenes/`。

`assets/demos/` 內的動態 WebP 與 SVG 分開製作。網頁版使用現版網站錄影，示範環境以模擬資料取代帳戶、片單和行情。Anime 在播放器內播放原創無聲短片，Android TV 則節錄自 Aulama Anime TV 的介面導覽。中英文卡片共用操作畫面，`-en` 版配英文說明。更換卡片時，請一併核對兩份設定檔和 README 的文字及連結。
