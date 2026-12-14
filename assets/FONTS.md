# 圖片使用的字體

`assets/` 內的 SVG 只嵌入用到的文字，字體均採用 SIL Open Font License 1.1：

- [Fredoka](https://github.com/hafontia-zz/Fredoka-One)：英文與數字
- [Resource Han Rounded](https://github.com/CyanoHao/Resource-Han-Rounded)（HK Heavy）：中文標題

重新產生：`uv run --with fonttools --with brotli python tools/build.py <存放字體與圖示的資料夾>`
