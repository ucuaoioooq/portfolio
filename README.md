# 高泽 · 个人作品集（纯静态版）

个人作品集网站，展示游戏策划、展示空间与公共艺术项目。页面与资源通过 GitHub Pages 静态部署。

## 线上地址

https://ucuaoioooq.github.io/portfolio/

## 当前作品

- **基于麒麟文化的沉浸式专题展示空间设计**：展示空间设计，9 页 PDF。
- **裂隙中的生长**：公共艺术设计，5 页 PDF。
- **飞车突围**：俯视角车辆生存射击 Roguelike 项目，保留在线试玩入口。

## 目录说明

- `index.html` — 首页、作品索引与项目详情。
- `qilin.pdf` — 麒麟文化专题展示空间作品。
- `growth.pdf` —《裂隙中的生长》公共艺术作品。
- `road.pdf` —《飞车突围》项目作品。
- `road-cover.jpg`、`p-01.jpg` ~ `p-13.jpg` — 首页与作品卡片预览图。
- `pdf.js`、`worker.js` — 浏览器 PDF 预览依赖。

## 更新作品文件

替换作品 PDF 时，保持文件名不变：

1. 将新版麒麟作品上传并覆盖根目录的 `qilin.pdf`。
2. 将新版《裂隙中的生长》上传并覆盖根目录的 `growth.pdf`。
3. 提交到 `main` 分支，GitHub Pages 会自动更新。

作品详情页直接读取对应 PDF，因此 PDF 页数变化时不需要再手工制作逐页预览图。

## GitHub Pages

仓库：https://github.com/ucuaoioooq/portfolio

在仓库 Settings → Pages 中选择 `Deploy from a branch`，分支选择 `main`、目录选择 `/(root)`。推送后等待 Pages 完成部署即可。
