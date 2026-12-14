# 點樣更新呢個個人頁

- `profile.json`：標題句子、數字、開源作品、時間線同工具清單。
- `build.py`：由 `profile.json` 畫出 `assets/` 入面嘅動畫 SVG（標題、數字、開源作品卡、時間線、工具跑馬燈）。每張圖只嵌入用到嘅字同圖示，唔使連外部服務。

```bash
uv run --with fonttools --with brotli python tools/build.py <放字體同圖示嘅資料夾>
```

字體係 Fredoka 同 Resource Han Rounded HK Heavy（SIL OFL 1.1，見 `assets/FONTS.md`）；圖示係各產品自己嘅 App 圖示。

`assets/demos/` 嘅 GIF 係由 aulama.org 首頁嘅產品示範動畫錄落嚟，用嘅係虛構示範資料；每張都剪成一個無縫循環，每秒 15 格。
