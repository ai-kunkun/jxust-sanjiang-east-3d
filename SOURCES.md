# 重建依据与误差

校园为江西理工大学三江校区东园，位置在江西赣州。资料整理于 2026 年 12 月。轻量版由 Blender Python 生成，精细版从项目方提供的东园 V08 场景网格与航迹转码。两个版本都在浏览器中实时绘制。原始校方影像、个人实拍、设计图、商业地图瓦片、原始协作包和西湖大学项目的资产均未打包。

## 资料记录

| 编号 | 原始资料 | 在项目中的用途 |
| --- | --- | --- |
| MAP-26 | [校方校园地图](https://www.jxust.edu.cn/jxustn/zjjl/xydt.htm) · [东园地图指引](https://www.jxust.edu.cn/images/dydt2026.jpg) · [较早版指引](https://www.jxust.edu.cn/info/1010/34656.htm) | 方位、楼名、分区、南阳门、北华门、东昇门、金环大道与金缘大道等。示意图有形变，以拓扑关系为主 |
| OSM | [东园校界 637743987](https://www.openstreetmap.org/way/637743987) · [图书馆 1491861502](https://www.openstreetmap.org/way/1491861502) · [水体 1491875290](https://www.openstreetmap.org/way/1491875290) | 校界、道路、球场、建筑与河岸轮廓投影。保留来源 ID、版本和日期 |
| SAT | [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer) | 仅目视检查操场、图书馆、院落开口方向、水岸与北部住宅的位置关系。未复制影像或从影像描图 |
| PLAN-01 | [江西省建筑设计研究总院集团项目案例](https://www.archina.com/index.php?a=show&g=works&id=160119&m=index) | 阅读总图、校门、图书馆、宿舍、体育馆、桥与中轴实景。方案上的场地与已建实景有差异，以校方实景为准 |
| PHOTO-01 | [南阳门正面](https://www.jxust.edu.cn/info/1429/36307.htm) · [旗台](https://www.jxust.edu.cn/info/1429/36327.htm) | 校名石、栏杆、旗台与图书馆的透视和遮挡 |
| PHOTO-02 | [南侧鸟瞰](https://www.jxust.edu.cn/info/1010/30219.htm) · [体育馆](https://www.jxust.edu.cn/info/1429/36311.htm) · [冶金广场](https://www.jxust.edu.cn/info/1429/36319.htm) · [斜看中轴](https://www.jxust.edu.cn/info/1429/36321.htm) | 轴线、屋面层次、体育建筑折板与橙色檐口、广场雕塑构图 |
| PHOTO-03 | [图书馆黄昏水岸](https://www.jxust.edu.cn/info/1429/36317.htm) | 冠带、玻璃明暗、夕照和倒影 |
| PHOTO-04 | [拱桥与图书馆](https://www.jxust.edu.cn/info/1429/36326.htm) | 单孔白桥、深色栏杆、岸坡与水草 |
| FILM-25 | [校招生网宣传片](https://zs.jxust.edu.cn/zsxxwold/info/1171/3257.htm) | 静音抽帧，按约 00:34 的中轴航拍估计相机，检查楼群间距及高度 |
| FILM-26 | [一卷江理，暮色三章](https://weixin.qq.com/sph/A5huISfSuA) | 微信视频号的东园片段约 00:32 处作为屋顶天窗、北向中轴和绿化带的视觉参考。这一段带三维表现，未作航测依据 |
| PHOTO-05 | [三江校区鸟瞰图](https://www.jxust.edu.cn/info/1429/36310.htm) · [图书馆夜景](https://www.jxust.edu.cn/info/1429/36334.htm) · [印纹雕塑](https://www.jxust.edu.cn/info/1429/36335.htm) | 检查建筑相对位置、幕墙发光带、红色雕塑及基座层次 |
| LOCAL | 项目方的广场秋照、图书馆东草坪及湖畔夕照共三张实拍 | 仅用于离线比对。通过校准视线、画幅、焦距、建筑和绿化遮挡关系调整两个版本。机位见 `data/places.json` 和 `data/alignment.json`，未公开原图 |
| V08 | 项目方提供的 JXUST-East-V08 | Day 版的可见建筑、栏杆、树木、铺地、镜头和 Flight 路线用于精细版。Dusk 版用于在本机对照棚架、夜灯和水面。源文件保留在项目方本机 |
| TEXT | [校园参观记录](https://ltx.jxust.edu.cn/info/1124/3115.htm) · [东园食堂名称](https://jxust.edu.cn/info/1561/39857.htm) · [校园摆渡车](https://xyfwzx.jxust.edu.cn/info/1156/2052.htm) · [共享单车](https://yz.jxust.edu.cn/info/1266/2709.htm) | 围屋式构图、悯农堂与思源阁名称、客车外观及生活物件 |
| REF | [西湖大学云谷漫游](https://github.com/Tesla-SHT/westlake-yungu-3d) | 启发了网页版校园漫游、离线体验与单独过山车入口。检索 GitHub 未找到可直接复用且覆盖东园的开放校模。本工程重新编写几何与程序，未移植该校建筑或音乐 |

“学术环、学术会堂、图书中心”是参考中给出的功能性称呼。此处对应金环大道两侧学术组团、启航会议中心及志远会议中心、图书馆。东园并没有照搬参考校区的环形楼。桥梁的方向性称呼、沿岸机位名称、两条过山车线路为项目内命名。

## 坐标、置信度与估算

- 图书馆中心取 WGS84 经度 114.75879656、纬度 25.79623374。用局部平面近似，经纬度每度分别按 100270 和 110777 米换算。以 28.73° 校轴旋转对齐道路。Three.js 为 X 向校园东、Y 向上、Z 向南阳门，Blender 为 (X, −Z, Y)。地图中的北箭头表示地理北。
- 较有把握的是总体分区、道路关系、宿舍数量、主要建筑的相对位置、图书馆方形轮廓与圆形中庭、体育馆的檐缘配色、南门至图书馆的视线。57 个建筑体量中部分是同一建筑的两翼和连廊，不等于 57 栋独立楼。
- 轻量版中等把握的是图书馆约 106.7 × 104.4 × 35.65 米、体育馆约 105 × 65 × 32.6 米、文山楼和阅道楼约 30 米。结合开源平面轮廓、可辨楼层、标准跑道和多机位比例反推。小数用于保持模型一致，不代表测量精度。宿舍按六层，楼体约 22 米。桥面标高由通航外形与通行坡度推估。
- V08 的图书馆顶部标高约 40 米，印纹约 17 米，轻量版印纹约 11 米。台基与高度基准、植栽密度、环岛和湖岸在两套模型中有差异。V08 基本保留原有楼体和雕塑的比例，另用 `models/reference/photo_details.py` 调整阅道楼西门石材与门厅、东侧草坪地形和植物，并补上水岸路灯。精细版的[广场](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#plaza)、[草地](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#lawn)、[晚霞](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/detail/#sunset)使用 `data/alignment.json` 的近似机位。另可切到轻量版的 [秋照](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#plaza)、[草坪](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#lawn)、[晚霞](https://ai-kunkun.github.io/jxust-sanjiang-east-3d/#sunset) 三个近似同角度视点。实拍相机的精确位置、焦距和拍摄时刻未知。
- 不确定项包括门窗数量、实际标高、艺术中心、北门、梅园及赣南实验室局部体量、冶金女神形态、文化长廊浮雕、校名字形、植物品种、局部步道与停车点。门楼、住宅远景、地形、门牌、桥梁、水位和车模均有简化，真实树木逐年生长，照片也不在同一天拍摄。地面采用平面基准，未使用激光点云或 DEM。建筑内部未建模。
- 校园之外为环境示意。上犹江中心线取自 OSM，河宽为视觉估算。北部临江大道和校外干道主要取自开源路网。夜灯、雪景、行车路线与运镜是体验设计。

## 图像与灯光的适用范围

影集中的 181 张静帧和 9 张全景均为 Cycles 渲染，三张实拍对位图是按照片匹配视角的三维重建。黄昏参考校方湖畔照片和项目方提供的夕照。夜景的体育馆墙面、球场投光灯、校名石、女神雕塑和桥腹补光根据网格与灯位估算，亮度、颜色和开启时间未经现场测量。白天云量、雪景和四季运镜用于体验。屋顶设备、校外住宅的层数和树龄等仍有不确定性。

## 可复用数据与许可

[OpenStreetMap 版权说明](https://www.openstreetmap.org/copyright) · [ODbL 1.0 全文](https://opendatacommons.org/licenses/odbl/1-0/)

© OpenStreetMap contributors。数据文件 `data/osm.json`、`data/river.json`、`data/world.json` 以及提取出的地理数据库依 ODbL 1.0 提供。修改包括筛选要素、投影、补足通道、修正个别桥接点、院落与名称、估算体量及生成碰撞多边形。模型和渲染画面使用这些数据，请保留相应署名。

无需联网即可使用仓库中的快照重建。若需刷新，先在本地保存 [校园范围 OSM XML](https://api.openstreetmap.org/api/0.6/map?bbox=114.7507,25.7895,114.7675,25.8035) 与 [北侧河流 OSM XML](https://api.openstreetmap.org/api/0.6/map?bbox=114.7423,25.7910,114.7673,25.8112)，然后运行 `python scripts/survey.py campus.osm river.osm`。地图持续变化，先核对缺失 ID、关系和建筑变动。只需处理快照时不应重新请求接口。

- 源代码与项目自行编制的文档使用 [MIT](LICENSE)。程序化生成的模型和纹理在作者有权授予的范围内随本项目开放使用，保留地图来源及第三方权利说明。
- 精细版网格和航线使用项目方准予开源的简化衍生数据。采集时跳过原 31A、31B、31C 三组人物和交通配景。自建模型可按本项目许可使用。V08 的原始工程、其他外部模型和第三方照片不随项目转授权。
- 精细版使用 [Poly Haven 的 CC0 素材](https://polyhaven.com/license)。阔叶树参照 [Tree Small 02](https://polyhaven.com/a/tree_small_02) 和 [Island Tree 02](https://polyhaven.com/a/island_tree_02) 等原工程树木，转为几何分枝、叶片组和 Cycles 双向树冠纹理。地面纹理为 [Leafy Grass](https://polyhaven.com/a/leafy_grass)、[Granite Tile 04](https://polyhaven.com/a/granite_tile_04)、[Sandstone Blocks 08](https://polyhaven.com/a/sandstone_blocks_08)、[Worn Asphalt](https://polyhaven.com/a/worn_asphalt)。`materials.py` 用原素材清单校验四种纹理，校名石使用原工程自带的题刻纹理。
- 标题和界面使用系统字体。三维题字选用 [Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng)，由 FontTools 抽取子集并更名。字体子集沿用 [SIL OFL 1.1](models/fonts/OFL.txt)。可通过 `python scripts/inscription.py MaShanZheng-Regular.ttf` 重建。
- 运行时依赖 [Three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) 和 [fflate](https://github.com/101arrowz/fflate/blob/master/LICENSE) 使用 MIT 许可。网站和离线 HTML 含许可文本。打包工具、测试工具和 Blender 分别遵循其原有许可。
- 《三江四时》为本项目使用 OpenAI Sound 生成的 120 秒原创器乐音轨，网页使用本地 MP3，影片使用[原始 WAV](https://github.com/ai-kunkun/jxust-sanjiang-east-3d/releases/download/v1.2.0/Sanjiang-Four-Seasons.wav) 编制。未使用校歌、宣传片音轨或参考网站音乐。校名和建筑归属各自权利人。本项目与学校无隶属或代言关系。
