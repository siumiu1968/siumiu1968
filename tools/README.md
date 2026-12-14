# 如何更新這個個人頁

- `profile.json`：標題句子、數字、開源作品、時間線與工具清單。
- `build.py`：根據 `profile.json` 繪製 `assets/` 內的動畫 SVG（標題、數字、開源作品卡、時間線、工具跑馬燈）。每張圖只嵌入用到的文字與圖示，不需要連接外部服務。

```bash
uv run --with fonttools --with brotli python tools/build.py <存放字體與圖示的資料夾>
```

字體為 Fredoka 與 Resource Han Rounded HK Heavy（SIL OFL 1.1，見 `assets/FONTS.md`）；圖示為各產品的 App 圖示。

`assets/demos/` 內的動圖錄製自 aulama.org 首頁的產品示範動畫，使用虛構示範資料；每張都剪成無縫循環，每秒 12 格。Anime 一張因包含影片片段，改用 WebP 以縮小檔案。
