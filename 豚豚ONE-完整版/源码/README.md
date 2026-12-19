# 豚豚 ONE · T02 · 完整版 · 六题联动 · 一笔互助串起校园生活

把带饭、授权、担保、信用、匹配和日记放进一个应用。各模块使用同一组身份，按订单号跟踪进度。

**本版差异化创新**：新增：协商直播间（#11）、红队演练场（#12）、担保资金流向与状态机实况（#13）、规则溯源与关系图谱（#14）、十单作战板与解释卡（#15）、性格指纹与心情豚豚（#16）。

**深浅双主题**：界面支持浅色 / 深色两套主题。右下角圆形按钮一键切换（首次访问跟随系统偏好），选择仅保存在本机浏览器 localStorage，不改变业务数据与状态机。

## 运行

- Windows x64：双击本包内的 `TuntunONE.exe`；浏览器会打开 http://127.0.0.1:8210/#home 。保持控制台运行，按 Ctrl+C 停止；端口占用可追加 --port 9021。程序无需 Python 或其他项目文件夹。
- 入口：首页 → 全部服务 → 验收中心。手机宽度可在浏览器设备模式中查看；本机体验只监听 127.0.0.1。界面使用虚构档案、地点和虚拟积分，不接入商家、真实收付款或 GPS。
- 体验库默认身份为小满，点右上角切换。普通标签页共享登录；若多人同屏，请用 Chrome、Edge 和独立隐私窗口。云朵是演示管理员。新手演练请使用新空库。
- 如需单独注册：运行 TuntunONE.exe --accounts 后访问 http://127.0.0.1:8310/ 。注册虚构账号；不同浏览器可互加好友。接单方需在接单大厅打开接单偏好。 不与体验库互通。
- 数据：%LOCALAPPDATA%\TuntunONE\all\ 下的 demo.sqlite3 或 plus.sqlite3。启动前可指定 TUNTUN_ONE_DATA 为新目录，程序在其中创建 all 子目录。更换端口不会重置账本。

## 五分钟演示

1. **发起互助**：在首页选交接点和代取项目，或输入“一份照烧鸡腿饭，二食堂到图书馆东门，45 分钟内，6 积分”。核对任务卡后才授权冻结。
2. **协商与跟单**：在定向邀请中切换为一位受邀同学，提议 8 分。小满确认见面、地点与差额；接单人取件并送达，小满确认收到，单独放款。
3. **互评与日记**：在同一订单下双方分别评分，查看信用变化；授权生成订单日记，核对时间线并保存分享图。
4. **授权与匹配**：从「全部服务 → 验收中心」打开各题。另用阿禾发起三项授权，或在智能派单粘贴十条虚构求助，查看四维评分。

## 开发与复测

在包含 launcher_one.py 的源码目录中执行（Python 3.11+，推荐 3.12；在独立虚拟环境安装依赖）：

~~~powershell
python -m pip install -r requirements.txt
python -B -X utf8 launcher_one.py
# 结束体验后，安装以下测试依赖。已有 Chrome 或 Edge 时可跳过 chromium 安装。
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -B -X utf8 -W ignore -m unittest discover -q
python -B -X utf8 qa_edition.py --capture ../复测
# Windows 重新构建：输出到源码的上级目录，建议在另一个副本中构建
python -m pip install -r requirements-build.txt
python -B -X utf8 build_one.py
~~~

- 代码仓库：在交付目录可执行 git clone ./TuntunONE.bundle local-src。源码目录也可直接打开。仓库不含数据库、登录会话或个人模型密钥。
- edition.json 的 id 为「all」，随程序打包。editions.py 和 suite.py 在服务端选择功能与允许的写操作。界面由 plus.js、market.js 和各业务模块呈现。账户、事务及模拟用户逻辑由本包自带；测试只用独立临时库。
- 本版使用 Python / FastAPI / SQLite 与原生 HTML、CSS、JS，前后端同进程部署（FastAPI 同时提供 JSON 接口与静态页面），数据存放在本机 SQLite。**AI 模型说明**：意图解析默认使用离线规则引擎；可选接入 DeepSeek（模型 deepseek-flash，接口 api.deepseek.com），只有配置环境变量 DEEPSEEK_API_KEY 后才会启用，且仅发送当前求助/订单文本，不发送账号、位置或日志，未配置时全程离线。未使用其他第三方大模型。**准确率自测**：规则引擎在 #12 内置 15 条套话自检中 15/15 拒答（见验收记录）；对可选 DeepSeek 模型未做准确率评测，其输出仅作候选解析，关键信息仍须本人确认与授权，不以自动判断替代本人授权。提供的源码基于原有豚豚 ONE 工程。
- 设计参考：[mpvue-meituan 的分类和订单流程](https://github.com/guangqiang-liu/mpvue-meituan) 与 [vue-meituan 的点单交互](https://github.com/redsanjin-1/vue-meituan)，未引用其代码、抓包数据或品牌素材。图标许可见 lucide-license.txt。照烧鸡腿饭来自已有素材，菜单图集和骑手插画为本次生成。 豚豚形象仅用于本题演示。
