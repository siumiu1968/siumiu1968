# 如何更新這個個人頁

- `profile.json`：標題句子、數字、開源作品、時間線、各段標題與工具清單。
- `build.py`：根據 `profile.json` 繪製 `assets/` 內的動畫 SVG（標題、各段標題、數字、開源作品卡、時間線、工具跑馬燈、結尾橫幅）。每張圖只嵌入用到的文字、圖示與插畫，不需要連接外部服務。

```bash
uv run --with fonttools --with brotli python tools/build.py <存放字體、圖示與插畫的資料夾>
uv run --with fonttools --with brotli python tools/build.py <存放字體、圖示與插畫的資料夾> en
```

第二行根據 `profile.en.json` 繪製英文版（檔名加上 `-en`），供 `README.en.md` 使用。頂部的語言切換按鈕（`lang-*.svg`）在第一行時一併繪製。

- 字體：Fredoka 與 Resource Han Rounded HK Heavy（SIL OFL 1.1，見 `assets/FONTS.md`）。
- 圖示：各產品的 App 圖示與 Aulama 品牌標誌。
- 插畫：aulama.org 首頁的場景插畫，裁切並壓縮後放在 `scenes/`。

`assets/demos/` 內的產品卡是動態 WebP：以產品自己的插畫為背景，中間播放 aulama.org 首頁的產品示範動畫（虛構示範資料），每張剪成無縫循環，每秒 12 格。檔名加上 `-en` 的是英文介面的版本。
