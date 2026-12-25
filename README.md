# 高泽 · 个人作品集（纯静态版）

已去除 Supabase / Cloudflare 后端依赖，页面、图片、PDF 全部为本地静态文件，已部署到 GitHub Pages（免费、无需实名/备案）。

## 线上地址

https://ucuaoioooq.github.io/portfolio/

## 目录说明

- `index.html` — 首页与作品数据（作品清单写死在文件内的 `projects` 数组）
- `reader.js` / `pdf-preview.js` / `pdf.js` / `worker.js` — PDF 在线预览
- `qilin.pdf` / `growth.pdf` / `road.pdf` — 三份作品 PDF
- `road-cover.jpg` — 飞车突围封面
- `p-01.jpg` ~ `p-13.jpg` — 麒麟展厅、公共艺术预览图
- `p01.jpg` ~ `p10.jpg` — 飞车突围预览图

## 部署方式（GitHub Pages）

1. 仓库：https://github.com/ucuaoioooq/portfolio
2. 仓库 Settings → Pages → Source 选「Deploy from a branch」，Branch 选 `main` / `(root)`，保存。
3. 推送/上传文件后等待 1–2 分钟自动构建，即可通过上面的地址访问。

## 以后修改 / 替换 / 新增作品

纯静态站点没有后台在线上传，更新方式：

1. **替换同名文件**：把新的 PDF / 图片用同名覆盖后重新上传，不用改代码。
2. **改文字或加作品**：编辑 `index.html` 顶部 `projects` 数组里的标题、分类、介绍、页数、文件名；图片/PDF 一并上传到仓库根目录。
3. 提交到 `main` 分支，等 Pages 重新构建（约 1–2 分钟）即可生效。

> 注意：本仓库是项目页（地址带 `/portfolio/` 子路径），所有资源路径用相对路径，不要写成以 `/` 开头的根路径。
