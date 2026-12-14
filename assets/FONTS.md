# 圖片入面嘅字體

`assets/` 嘅 SVG 只嵌入用到嘅字，字體都係 SIL Open Font License 1.1：

- [Fredoka](https://github.com/hafontia-zz/Fredoka-One)：英文同數字
- [Resource Han Rounded](https://github.com/CyanoHao/Resource-Han-Rounded)（HK Heavy）：中文標題

重新產生：`uv run --with fonttools --with brotli python tools/build.py <放字體同圖示嘅資料夾>`
