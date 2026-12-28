# 江理漫游 · 江西理工大学三江校区东园

[![图书馆湖畔 · 在浏览器中实时绘制](docs/lakeside.jpg)](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#sunset)

**[湖畔精细版](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/)　[四季航拍](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#flight)　[精细版过山车](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#ride)　[离线下载](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest)**

**[东园放映室](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/)　[飞越东园](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/#flight/15)　[四季环线](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/#ride/55.1)　[水岸短线](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/#lake/2.3)**

**[东园影集](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/)　[湖畔昼夜对照](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/#A01/night/compare)　[南阳门雪景](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/#A05/snow)　[九处全景](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/360.html)**

**[走进南阳门](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/)　[四季过山车](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/coaster/)　[一分钟航拍](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#flight)　[黄昏的图书馆](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/?weather=dusk#lake)**

在赣州，从客家大道边的校名石出发，走过冶金广场和中华冶金文化长廊，去图书馆旁看水面倒影。再往北是大学生公园、梅园和北华门。打开地图可以去两侧的学院楼、宿舍、食堂、体育馆、标准田径场和赣南实验室。

非官方外景重建。精细版使用项目方提供的东园 V08 建筑网格和原相机，结合照片校正局部细节。轻量版按公开资料和人工标定估算建筑轮廓、相对高度与视点。没有室内全景、现场测绘或校方竣工数据。细部和季节景象含艺术处理，不能用作实地导航。详见[资料、尺度与估算](SOURCES.md)。

## 从精细版检查建筑

先看[湖畔晚霞](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#sunset)、[东草坪](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#lawn)和[冶金广场](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#plaza)三个近似实拍角度。也可以乘坐[水岸短线](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/?line=lake#ride)，从低处观察步道、桥洞和岸线。

- **本地打开**　下载[离线包](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest/download/JXUST-East-Offline.zip)，解压并双击 `index.html`。需有 WebGL 2，断网可用。用[静态站点包](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest/download/JXUST-East-Website.zip)可以自行托管。
- **从影片走进校园**　打开[放映室](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/)，选航拍、主环线或水岸短线。选取镜头后，点「从此刻进入 3D」会在对应相机暂停。按空格继续，按 Esc 改为自己飞行。可直接选镜头，无需先下载视频。详见[离线放映与影片复现](docs/放映室.md)。
- **看高清静帧**　[下载完整影集](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest/download/JXUST-East-Gallery-4K.zip)。解压后打开 `index.html`，拖动对比晴昼、黄昏、夜晚或雪景。打开 `360.html` 环视 6K 全景。纸面展示可直接使用 `hero` 文件夹的三张 PNG。详见[渲染与复现](docs/影集与服务器渲染.md)。
- **继续建模**　[精细版 Blender 工程](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest/download/Sanjiang-East-HD.blend)含可编辑的建筑、植物实例、相机、灯光和带关键帧的四季列车。[水岸线工程](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/latest/download/Sanjiang-East-Lake.blend)可单独编辑短线。[轻量版](models/Sanjiang-East.blend)和[工程生成脚本](models)均随源码提供。
- **核对资料**　[建筑实拍索引](docs/建筑实拍索引.md)收录校方和设计单位的资料链接。[验证记录](docs/验证.md)说明画面、碰撞、运镜和流量的检查方法。
- **复用开发提示词**　东园版有[可编辑文本](docs/东园漫游-开发提示词.md)和[六页图文 PDF](docs/东园漫游-开发提示词.pdf)。图像来自本项目的浏览器渲染，点击可直达机位。

## 选择场景

| 入口 | 内容 |
| --- | --- |
| [精细版](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/) | 用东园 V08 网格漫游。可在地图里搜索 67 个相机编号，例如 [A05 南阳门](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#A05)、[C05 阅道楼](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#C05)、[C07 宿舍](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#C07)、[E08 拱桥](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#E08)。按 T 播放 12 段原模型航线 |
| [轻量版](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/) | 从南阳门步行出发，适合手机和网络较慢的环境。含 57 个地标及视点，有 [广场](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#plaza)、[图书馆草坪](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#lawn)、[水岸夕照](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#sunset) 三个按实拍调校的构图 |
| [四季过山车](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/coaster/) | 直接登上轻量版列车。两个版本都能乘车、看全景、导出截图和接管飞行 |
| [放映室](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/) | 3 部 Cycles 影片，22 个章节。网页有 540p 和 1080p 两档，4K 原片在 [Releases](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/tag/v1.2.0) 独立下载。打开离线包的 `films.html` 可选取本地 4K 原片 |
| [影集](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/) | 70 个取景位置，181 幅外景与 9 幅全景。用「进入漫游」切换到该处的实时视角。影集里的照片对位图全部由三维模型渲染，未内嵌私有实拍 |

两版独立加载。右上角可切换，点击声音图标后才加载音乐。第一次联网进入后，等操作指南显示“已缓存场景”，同一浏览器就能离线重开访问过的版本。清理站点数据或设备自动回收缓存后需要重新联网。首次就遇到限流时，可从 GitHub Releases 取得离线包。

## 怎么玩

| 功能 | 电脑 | 触屏 |
| --- | --- | --- |
| 步行 | WASD 或方向键，按住 Shift 加速 | 左侧摇杆 |
| 环视与缩放 | 拖动画面，滚轮缩放 | 单指拖动，双指缩放 |
| 自由飞行 | F 切换，E 上升，Q 下降 | 点击飞行，按住升降按钮 |
| 校园地图 | 按 M，搜索地标或点图传送 | 点小地图或当前地标 |
| 全景 | V 切换，双击暂停旋转，K 导出 2∶1 全景图 | 点全景，用指南中的保存截图 |
| 自动航拍 | T 开始，空格暂停，Esc 接管 | 点航拍，用进度条和播放控件 |
| 四季过山车 | R 上车，W / S 换向，C 切到车尾 | 点四季过山车，用底部面板控制 |
| 清屏与截图 | H 隐藏界面，K 保存画面 | 点击右上角问号使用相应操作 |

从地图可以切换两条虚构轨道，或选择地标跳到最近的轨道位置。主环线约 5.61 km，120 秒。学术水岸线约 2.20 km，55 秒。乘车时随行程切换花开、夏雨、秋色与冬雪。右上角扬声器开启为本项目生成的配乐《三江四时》。步行和自由飞行时可以自行切换晴昼、黄昏、夜晚、落雪、夏雨。

## 本地运行

建议使用 Node.js 22 和支持 WebGL 2 的浏览器。源码包括预生成的模型和所有运行时资源，无需地图密钥、外部 CDN 或 Blender 即可启动。

```sh
npm ci
npm run build
npm start
```

打开 [本地校园](http://127.0.0.1:4180/)、[本地精细版](http://127.0.0.1:4180/detail/)、[本地过山车](http://127.0.0.1:4180/coaster/) 或 [本地放映室](http://127.0.0.1:4180/films/)。开发服务器也支持 GitHub Pages 项目子路径。修改源码或模型后，重新执行 `npm run build` 并刷新。

- `npm run package` 依次构建网站、离线版本，在 `.tmp/release` 输出两份 ZIP。可用 `OUT` 指定打包目录。
- `npm run offline` 将模型、纹理、音乐、程序和许可证内嵌为 `offline/east.html`、`offline/detail.html` 和 `offline/coaster.html`。各自可独立双击打开，使用系统浏览器，无需本地服务器。
- `npm test` 检查模型完整性、地标落点、碰撞、桥梁、台阶、线路净空、季节曲线、逐帧机位、影片校验值及按需加载。
- 在一个终端运行 `npm start`。安装 Chrome 后在另一个终端运行 `node tests/browser.mjs --offline`、`node tests/cache.mjs` 和 `node tests/detail-browser.mjs --offline`。可用 `CHROME` 指定浏览器路径，`TOUR_URL` 指定待验证网站根路径并保留末尾斜杠。
- `npm run build` 生成可部署的 `dist/`。发布时保留相对路径及 `.nojekyll`。本仓库使用 `main` 保存源文件，`gh-pages` 根目录保存生成的网站。

## 3D 工程

精细版采用 V08 建筑、乔木和相机的压缩衍生数据。使用 `npm run rail` 和 `models/reference/rebuild.py` 即可从本仓库重建精细版工程。环境、转换流程、通行网格、材质来源和机位约定见[精细版制作说明](docs/V08.md)。

轻量版使用 Blender 4.5 打开 [Sanjiang-East.blend](models/Sanjiang-East.blend)。按区域和用途组织集合，可编辑网格、材质、光照、关联植被和校准相机。米制坐标的原点位于图书馆中心。Web 端使用 [east.glb](models/east.glb) 的压缩副本，由 Three.js 批量实例化树木与灌木，并绘制季节、湖面反射和轨道。

需要重建时，使用 CPython 3.11 的独立虚拟环境。请先另存手工编辑的版本，生成过程会覆盖同名输出。

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r models/requirements.txt
python models/build.py --renders entrance axis water --width 1280 --samples 16
npm run build
npm test
```

- `python models/build.py` 重建场景、GLB、网页资源、阴影贴图和碰撞数据。请在单独的 Python 进程中运行。
- `python models/build.py --reopen --renders all` 打开保存好的工程，用 Cycles 渲染全部对照机位。
- `data/cameras.json`、`data/places.json` 和 `data/routes.json` 分别保存对照相机、预设地标和运镜路径。15 个宿舍入口由建模脚本写入 `data/world.json`。

## 开源与署名

项目代码采用 [MIT](LICENSE)。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，地理数据及其衍生数据库使用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。字形、媒体与第三方依赖详见 [SOURCES.md](SOURCES.md)。欢迎基于公开依据提交纠错。请标明拍摄日期、地点、观察方向与可分享范围。
