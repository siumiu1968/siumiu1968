# 更新個人頁

`profile.json` 和 `profile.en.json` 分別記錄中英文產品卡、開源專案和開發時間線。工具清單兩版共用。更新文案時，同步核對兩份 README 的連結和替代文字。

## 產生 SVG

```bash
uv run --with fonttools --with brotli python tools/build.py <素材資料夾>
uv run --with fonttools --with brotli python tools/build.py <素材資料夾> en
```

素材資料夾包含 Fredoka 和 Resource Han Rounded HK Heavy 字體（見 `assets/FONTS.md`）、設定檔指定的圖示，以及 `scenes/` 下的背景插畫。輸出包括開源專案卡、時間線和工具清單。

## 更換錄影

頁首的 `hello.webp` 使用 Aulama VPN 的 3D 吉祥物招手動作。`assets/demos/` 的產品卡來自現版網站錄影和 Aulama Anime TV 的介面導覽。網頁示範使用模擬資料，Anime 播放原創無聲短片。中英文共用操作畫面，英文檔名加上 `-en`。

更換動畫時，一併更新 `hello-still.webp` 或 `assets/stills/` 對應的靜態畫面，並在一般模式和減少動態效果模式下檢查顯示。
