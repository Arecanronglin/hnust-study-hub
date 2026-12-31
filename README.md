# 湖科大学习台 · HNUST Study Hub

> 湖南科技大学学生的本地一站式学习门户：**湖科大官网 / 本科生院资讯 + 学习通 + 知到（智慧树）在学课程 + 图书馆 / 知网 / 数据库 + 北大资料（讲义 / 习题 / 真题）+ 2026–2027 校历 / 考试倒计时 / GIS 真题练习**，一个页面全看完。
>
> ⭐ 如果这个项目对你有帮助，欢迎到 [GitHub 仓库](https://github.com/Arecanronglin/hnust-study-hub) 点个 **Star**，这是对我最大的鼓励！
>
> 📝 版本更新记录：[CHANGELOG.md](CHANGELOG.md)（当前最新 v1.4.0 · 2026-12-25）

本项目是 **北京大学 All in One 改**：在开源项目 [PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)（北京大学教学网学习工作台，MIT 协议）的基础上，沿用其纯本地、自备 API Key 的思路，把北大 IAAA 登录与 Blackboard 取数换成了 **湖南科大公开页面抓取 + 学习通 / 知到学生端扫码登录与课程接口**，界面与交互按湖科大重做；并新增了湖科大校内系统入口、首页快捷跳转、刷课助手与「联系我」页。

## 开发分支预览（未发布）

本分支用于开发与验收，不是已发布版本，稳定版下载链接保持 v1.4.0。

- 登录首页优先展示学习通跨课程的待交作业、考试和近期未读通知；部分失败、未知状态、分页限制有明确提示。知到、雨课堂和融合门户待办暂未验证，不显示为零。
- 我的计划：不登录也可添加个人待办、可选截止时间、完成/恢复/删除；数据存于本机 `data/personal_tasks.json`，无云同步。
- 课程详情页支持手动强制刷新、缓存过期后重读与回到页面更新；账号切换清理前端额外数据。
- 资料页仅启用已检测到且大小匹配的文件链接，提供缺失提示与原站/导入指引；无需自动下载。
- 播放辅助脚本 v0.2 开发版拓宽学习通章节和视频 iframe 的兼容范围，只使用播放器实际支持的速度，未确认平台任务点完成时不自动切章。真实账号尚待验收。
- 保留原始 9 个导航与既有功能、松柏绿/香槟金/米白视觉。仅基础 HTTP 客户端新增轻量 SOCKS 代理支持，无重型依赖。

审查依据及路线见 [docs/PROJECT_REVIEW.md](docs/PROJECT_REVIEW.md)。本地开发验证（Python 3.11–3.13）：

```bash
python -m unittest discover -s tests -v
python -m playwright install chromium
python tests/browser_smoke.py
python tests/playback_smoke.py
```

浏览器测试使用模拟平台数据，不登录真实账号、不调用 AI 模型或课程接口。Windows 实机、真实扫码及真课播放器需要单独验收。可用环境变量 `HNUST_TEST_CHROMIUM` 指定本机已有 Chromium 可执行文件。

---

## 一、现在能做什么

| 模块 | 状态 | 说明 |
| --- | --- | --- |
| 学习通扫码登录 | ✅ | 用手机学习通 App 扫码确认；无需在网页里输入账号密码 |
| 知到（智慧树）扫码登录 | ✅ 已实测 | 用手机知到 App 扫码；会话约 24 小时，过期重扫 |
| 我的课程（统一） | ✅ | 学习通 6 门 + 知到 1 门放同一网格；卡片带平台标识；支持 全部 / 学习通 / 知到 筛选与统一搜索 |
| 顶部导航 | ✅ | 首页 / **学习通课程** / **知到课程** / **刷课助手** / **AI 笔记** / **雨课堂** / **学习资源** / 湖科大官网 / **联系我**（9 项；1300px 以下导航单独一行可横滑） |
| 联系我 | ✅ | 独立「联系我」页：GitHub 主页（@Arecanronglin / Ronglin_Are，**只给仓库入口，不逐条列仓库**）+ 两个邮箱（Gmail / QQ 邮箱）+ QQ 号；支持一键复制、写邮件、快捷留言模板、Gmail / QQ 邮箱网页写信、复制邮件内容 |
| 学习通章节目录 | ✅ | 13 章 / 53 节（创业导论），含分组、已完成 / 待完成 / 未解锁状态；点击章节跳学习通官方页面 |
| 学习通课程扩展 | ✅ 已实测 | 课程详情新增 5 个页签：**章节 / 资料 / 作业 / 考试 / 通知**。资料可进文件夹/下载；作业显示 已完成/未交/倒计时；考试显示状态/结束时间/时长/答卷；通知=学习通通知中心（按课程筛选）+ 课程须知。实测高数B：资料 39、作业 19（13 完成 / 6 未交）、考试 2、通知 32 条 |
| 弹题 AI 提示 | ✅ 已实测（合成弹题） | 自动播放脚本检测到弹题会暂停视频，把题目发到 `/api/ai/hint`（用你配置的模型）显示「建议答案 + 解析」；**不会自动选择/提交**，可关「弹题AI」，也支持手动粘贴题目问 AI |
| AI 笔记（录播/录屏 → 笔记/导图） | ✅ 已实测 | 上传 mp4/mp3/m4a/wav/webm 等 → 本地 faster-whisper(small) 转写 → 你配置的模型生成结构化 Markdown 笔记 + Mermaid 思维导图（树形渲染/源码/复制/下载 .md）。实测 37s 音频：转写 8s、笔记 4s、8 分支 28 节点 |
| 雨课堂 | ✅ 扫码/QRC 已实测；登录后待你扫码 | 「雨课堂」页：雨课堂 App 扫码登录（本地生成二维码）+ 课程列表（只读）；课程卡片跳雨课堂官方页。首次若提示动态码验证，会引导去官方网页完成 |
| 校内统一认证连接 | ✅ 已实现；登录待你本人点一次 | 「湖科大官网 → 校内系统」新增「连接校内」：打开独立 Edge 登录窗口 → 你本人完成 CAS 登录（不保存密码）→ 保存会话 → 尝试读取融合门户用户/今日日程/消息/待办；成功后可复用同一 profile 打开教务 / 学工 |
| 知到课程目录 | ✅ 已实测 | 实测《中国近现代史纲要：专题及问题》：12 章 / 46 个视频，学习进度 81%，46/46 已完成；含时长与完成态（`watchState`）。AI 智慧课程显示进度/掌握度、跳知到学习页 |
| 首页快捷跳转 | ✅ 2026-12-25 新增图书馆/知网 | 请假（智慧学工）、占教室（教务教室借用）、成绩查询、学生课表、考试安排、课程评价、创新学分、教学周历、**图书馆**、**中国知网**、智慧学工、WebVPN、融合门户、教务系统（共 14 项，6 列；桌面显示为 6+6+2 三行） |
| 校历 · 考试倒计时 | ✅ 2026-12-25 新增 | 2026–2027 学年两学期校历按学校发布图片逐格抄录；首页新增倒计时条 + `#/exam` 页大倒计时。2026-12-25 实测：第一学期 · 第16周 周五，距期末考试周 16 天（2027-01-10）、元旦 7 天、寒假 29 天（01-23）；节点按本机日期动态计算 |
| **学习资源页**（`#/exam`，v1.4.0 改版） | ✅ 2026-12-25 新增 / 改版 | 顺序：**图书馆 · 知网 · 数据库（置顶三主卡）→ 北大资料 → 考试倒计时 / 校历 → 真题 · 练习**；页内快速导航 01–04；校历（两学期切换、今天高亮、教学礼拜/考试周标注）、**2026-12-25 GIS 实践考核回忆版**、公开资料线索、网传 AI 假卷避雷、12 道原创练习题（折叠答案）。原「校历·真题」更名「学习资源」，路由 `#/exam`（兼容 `#/resources`） |
| **北大资料**（新页第二段） | ✅ 2026-12-25 新增 | **11 组 / 155 份 / 约 191 MB**：你给的三组 22 份（计算机组织与体系结构 13、周明辉 · 开源讲解 4、北大信科 · 计算机基础资料 5）+ `lib-pku/libpku` 精选 133 份（计算机系统导论 18、计算概论 A 24、计算概论 B 11、数据结构与算法 47、算法设计与分析 11、程序设计实习 5、计算机网络与 Web 5、其他 CS 12）。按课程折叠、文件徽标 / 大小、展开全部 / 收起全部；PDF / 图片 / 文本在线预览，rar / zip / docx / pptx 等下载。资料存本机 `resources/pku/`（不进仓库 / zip） |
| 图书馆 · 知网 · 数据库 | ✅ 2026-12-25 新增 / 置顶 | 新页最前面三张主卡：**图书馆**（lib.hnust.edu.cn）、**中国知网**（cnki.net）、**数据库**（图书馆数据库导航：超星 wisweb，已购 / 试用数据库总入口）；「更多入口」= CARSI 校外访问 / 万方 / WebVPN。首页快捷跳转、湖科大官网常用入口也都有 图书馆 / 中国知网 |
| 刷课助手（自动播放脚本） | ✅ 已实测核心流程 + 弹题 AI | 学习通章节自动播放：自动点「视频」→ 静音播放 → 播完自动下一节；可调 1×/1.25×/1.5×/2×；弹题会暂停并让 AI 给提示（不自动提交）。**只模拟点击，不伪造进度**；仅支持学习通，有风控风险 |
| 模型 API 设置 + AI 学习助手 | ✅ | 用户自备 Key；预设 DeepSeek、豆包（火山方舟）、通义千问、智谱、月之暗面 Kimi、硅基流动、OpenAI、Ollama、自定义 OpenAI 兼容；可测试连接、结合课程进度聊天 |
| 湖科大官网 | ✅ | 校本部官网要闻、通知公告、学术讲座、学校简介、校训、关键数据 |
| 本科生院通知 | ✅ | 抓取 jwc.hnust.edu.cn 的评教、考试、选课等通知（已过滤潇湘学院/纯教师通知） |
| 校内系统入口 | ✅ | 融合门户、智慧学工、WebVPN、教务系统等官方直达（新标签页）；上方可「连接校内」复用统一认证会话 |
| 教务服务 & 常用入口 | ✅ | 成绩查询、个人课表、考试安排、课程评价、教务系统、融合门户、图书馆、**中国知网** 等直达链接 |
| 官网原页浏览 | ✅ | 「湖科大官网」页面内嵌 `https://www.hnust.edu.cn/`，可直接在站内浏览官网 |
| 搜索 | ✅ | 我的课程页按课程名 / 老师 / 学校即时搜索（跨学习通 + 知到） |
| 本地会话 | ✅ | 学习通 `data/session.json`、知到 `data/zhs_session.json`、雨课堂 `data/ykt_session.json`、校内 `data/hnust_session.json`；重启服务不需要重新扫码；可分别退出 |
| 移动端 | ✅ | 手机宽度下自动单列排版 |

### 还没做 / 下一步

- **湖科大校内数据**：统一认证「连接校内」已实现（独立 Edge 登录一次）；融合门户日程 / 消息 / 待办字段要等**你本人首次登录后**按真实响应校准；智慧学工待办/请假、教务成绩/课表的页面结构与接口还待登录后核对（当前先复用同一浏览器会话 + 官方入口）
- 知到的 **作业 / 考试 / 见面课**，以及知到的自动播放（目前自动播放只适配学习通；知到课程 46/46 已看完）
- 雨课堂目前只接 **App 扫码 + 课程列表**；回放、作业、公告、微信扫码登录待接
- 自动播放脚本的弹题 AI 只给「提示」，**不会自动选择/提交**；验证码 / 章节测验仍需手动
- 学习通的 **课程资料预览**（目前文件走官方下载；可加 get-preview-url 在线预览）
- 多学生同时使用（当前是「一人一机」的本地工具；要公开部署需做账号隔离与合规评估）

---

## 二、怎么打开

**GitHub 仓库：** <https://github.com/Arecanronglin/hnust-study-hub>（MIT 协议 · 欢迎 Star / Issue / PR）  
**更新日志：** [CHANGELOG.md](CHANGELOG.md)（v1.4.0 / v1.3.0 / v1.2.0 / v1.1.0 / v1.0.0 的增删改与升级说明）

**直接下载打包版：** [hnust-study-hub-v1.4.0.zip](https://github.com/Arecanronglin/hnust-study-hub/releases/download/v1.4.0/hnust-study-hub-v1.4.0.zip)（Release v1.4.0，约 11 MB；含全部预览截图，**不含北大资料文件**）

> ⚠️ **先解压再运行！** 不要在 zip 预览窗口里直接双击 `启动.bat`（脚本检测到 Temp 路径会提示退出）。
> 旧版 v1.1.0 把 faster-whisper/av 等大依赖也塞进了首次安装，很多电脑卡在 pip；**请用 v1.4.0**（环境安装与 v1.2.0 相同；v1.4.0 新增学习资源页：图书馆/知网/数据库置顶 + 北大资料 155 份 + 校历/倒计时/真题练习）。

### 全新电脑：只要双击 `启动.bat`

v1.2.0 起，启动脚本会自动处理环境，不需要你手动敲命令：

1. **找 Python 3.11–3.13**（推荐 3.12）：先查 `py` 启动器与常见安装目录；找不到（或只有 3.14/旧版）会自动用 Windows 自带的 `winget` 安装 Python 3.12（可能弹权限窗口，点“是”）；失败会给下载链接与安装说明。
2. **建 `.venv`**：已损坏/半成品会自动删除重建。
3. **装基础依赖**：先试清华镜像 → 阿里云镜像 → 官方 PyPI（单源超时 30s、自动重试；首次国内一般 **1–2 分钟**）。装完会 import 校验，缺了会补装。
4. **启动并打开浏览器**：<http://127.0.0.1:8792/>。
5. AI 笔记的本地语音转写是**可选**的，不在基础安装里；要用时再双击 **`安装AI笔记依赖.bat`**（安装日志 `data\setup-ai.log`）。

也可以手动（已装 Python 3.11–3.13 时）：

```powershell
git clone https://github.com/Arecanronglin/hnust-study-hub.git
cd hnust-study-hub
.\启动.bat
```

### 卡在“Python 环境”一步？对照排查

| 现象 | 处理 |
| --- | --- |
| 提示没装 Python / 找不到 Python | 脚本会尝试 `winget install -e --id Python.Python.3.12`。若自动装失败：打开 <https://www.python.org/downloads/windows/> 下载 Python 3.12，安装时务必勾选 **Add python.exe to PATH**，装完重新双击 `启动.bat`（不用重启电脑）。 |
| 卡在 venv / 提示创建虚拟环境失败 | 确认 `py -0p` 能看到 3.11–3.13；脚本会自动删掉损坏 `.venv` 重建。若报 pip 缺失，重装官方 Python 3.12（勾选 pip）。 |
| 卡在 pip install / 下载很慢（最常见） | 脚本依次尝试清华 → 阿里云 → 官方源；国内网络一般 1–2 分钟。若全失败：关掉代理/VPN、换网络后重试；日志在 `data\setup.log`。 |
| pip 报错要装 Visual C++ / 编译 `av` / 编译 `ctranslate2` | 旧版 v1.1.0 的问题。v1.2.0 基础安装**已移除** `faster-whisper / av / zhconv`，所有基础包都有现成 wheel，不需要编译器。请换 v1.2.0。 |
| 依赖装完但启动报 `ImportError` / 模块缺失 | 再双击一次 `启动.bat`：脚本会检测 import 并补装；仍不行把 `data\setup.log` 与黑窗口最后 20 行开 issue / 发邮件。 |
| 双击 zip 里直接运行 / 闪退 | 先把 zip **全部解压**到普通文件夹，再双击解压后的 `启动.bat`。 |
| 想用 AI 笔记上传转写 | 双击 `安装AI笔记依赖.bat`（约 100–200MB）；首次转写自动下载语音模型（base 约 141MB，small 约 461MB）。不装也能：直接粘贴文稿 → AI 整理笔记/导图。 |

### 本机已部署时

1. 双击文件夹里的 **`启动.bat`**（如果服务已在运行，它会直接打开浏览器）。
2. 浏览器自动打开 `http://127.0.0.1:8792/`。
3. 关闭服务：双击 **`停止服务.bat`**，或者关闭 `启动.bat` 的黑窗口。

> 仓库里**不包含**任何登录态 / API Key / 缓存：`data/` 整个目录在 `.gitignore` 里，学习通 / 知到 / 雨课堂需要各自扫码登录，模型 API 由使用者自己填。仓库只带界面预览截图（已做隐私打码）与源码。

---

## 三、使用流程（重点）

1. 打开首页：顶部导航是 **首页 / 学习通课程 / 知到课程 / 刷课助手 / AI 笔记 / 雨课堂 / 学习资源 / 湖科大官网 / 联系我**；右上角「扫码登录」或首页「我的课程」区域都有二维码。
2. 打开手机 **学习通 App → 右上角扫一扫** → 扫页面二维码 → 手机上点「确认登录」。
   - 页面会自动轮询，约 1–2 秒后提示「登录成功」，并同步出你的课程。
   - 二维码过期（约 4 分钟）会自动换新；也可以点「刷新二维码」。
3. 课程会以卡片形式出现（6 门学习通课：大学生创业导论、玩转AIGC、26级考勤活动、大学英语1、中国近现代史纲要、高等数学B）。卡片左上角有「学习通」标识。
4. **连接知到（已实测）**：首页学习通课程下方（或「知到课程」页）有青绿色的「知到 · 智慧树 扫码登录」面板；用 **知到 App → 扫一扫** 扫码确认即可。也可以直接打开 <http://127.0.0.1:8792/#/zhs>。
   - 目前知到已同步到《中国近现代史纲要：专题及问题》（刘正妙，81%，12 章 / 46 个视频，46/46 已完成）。
   - 知到会话约 24 小时，过期后页面会提示重新扫码；在知到课程详情右侧有「退出知到登录」。
   - 顶部「学习通课程」「知到课程」分别直达两个平台的课程；「我的课程」的所有课程页仍可切「全部 / 学习通 / 知到」标签。
5. 点任意课程 → 课程详情页：
   - 学习通：封面、教师、学校、任务点进度、「在学习通打开」；左侧 **课程内容** 有 5 个页签：**章节**（13 章 / 53 节；绿色 ✓ = 已完成；橙色 = 待完成任务点；锁 = 未解锁；点章节打开学习通官方章节页）、**资料**（39 项，可进文件夹 / 下载）、**作业**（19 条，13 完成 / 6 未交；点条目去官方作答/看成绩）、**考试**（2 场；状态/结束时间/时长/答卷）、**通知**（学习通通知中心按课程筛出的 32 条 + 课程须知）。
   - 知到：封面、教师、学校、学习进度、「在知到打开」；左侧 **课程目录**（12 章 / 46 个视频；含时长、已完成状态）；点视频在新标签页打开知到官方学习页。
   - 右侧：课程信息、原页面入口、退出/小提示。
6. **首页快捷跳转**：横幅下面有一排快捷入口：**请假**（智慧学工）、**占教室**（教务 · 教室借用申请）、成绩查询、学生课表、考试安排、课程评价、创新学分、教学周历、**图书馆**、**中国知网**、智慧学工、WebVPN、融合门户、教务系统，全部新标签直达官方系统。再往下是 **考试倒计时条**（距离期末考试周 / 元旦 / 寒假还有几天，点「学习资源 · 北大资料」进新页）。
7. **刷课助手**（顶部导航）：自动播放学习通章节视频的小脚本 + 自备 API 的 AI 学习助手。脚本里新增 **弹题 AI 提示**：遇到弹题自动暂停，把题目发给模型显示「建议答案 + 解析」，但**不会自动选择/提交**。详见「刷课助手与 AI API」。
8. **AI 笔记**（顶部导航）：上传老师发的录播 / 录屏（或直接粘贴文稿）→ 本地 faster-whisper 转写 → 你配置的模型生成结构化笔记 + 思维导图（树形图 / Mermaid 源码 / 下载 .md）。详见「AI 笔记」。
9. **雨课堂**（顶部导航）：用雨课堂 App 扫码登录，同步雨课堂课程列表（只读）；课程卡片跳雨课堂官方页。详见「雨课堂」。
10. **联系我**（顶部导航）：我的 GitHub（@Arecanronglin）、邮箱 `arecan114514@gmail.com` / `2319241613@qq.com`、QQ `2319241613`；支持一键复制、写邮件、快捷留言模板、Gmail / QQ 邮箱网页写信；页脚也有 GitHub 和「联系我」入口；GitHub 卡片带「求 Star」入口。
11. 顶部导航切到 **湖科大官网**：
   - 校园要闻、通知公告、学术讲座、本科生院通知
   - 教务服务（成绩 / 课表 / 考试 / 评教…）
   - **湖科大 · 校内系统**：顶部「**连接校内**」→ 打开独立 Edge 登录窗口 → 你本人登录一次（不保存密码）→ 保存会话并尝试读取融合门户数据；下面仍是融合门户、智慧学工、WebVPN、教务系统入口（详见下文）
   - 常用入口（官网 / 融合门户 / 教务系统 / 本科生院 / 图书馆 / **中国知网** / 校园风光 / 校园地图 / 校历 / 智慧学工 / WebVPN）
   - 页面下方 **官网原页 · 站内浏览**：真实加载 `www.hnust.edu.cn` 首页，可以直接在站内看官网。
12. **学习资源**（顶部导航；`#/exam`，旧名「校历·真题」，兼容 `#/resources`）：页内快速导航 01 图书馆·知网·数据库 / 02 北大资料 / 03 校历·倒计时 / 04 真题·练习。
   - **图书馆 · 知网 · 数据库（放最前面）**：三张主卡 = 图书馆官网（lib.hnust.edu.cn）/ 中国知网（cnki.net）/ **数据库**（学校图书馆数据库导航：已购 / 试用数据库总入口，可按首字母 / 学科筛选）；下面「更多入口」= CARSI 校外访问（图书馆公众号指南）/ 万方 / WebVPN。校内 IP 可直接访问已购数据库；校外用 CARSI（融合门户账号）或 WebVPN。
   - **北大资料 · 讲义 / 习题 / 真题**：11 组 / 155 份 / 约 191 MB —— **你给的三组本地资料 22 份**（计算机组织与体系结构 13 份课件、周明辉 · 开源讲解 4 份讲义、北大信科 · 计算机基础资料 5 份）+ **从你 GitHub 收藏 `lib-pku/libpku` 精选下载 133 份**（计算机系统导论 18、计算概论 A 24、计算概论 B 11、数据结构与算法 47、算法设计与分析 11、程序设计实习 5、计算机网络与 Web 5、其他 CS 12）。点课程展开 → 点文件在线预览 / 下载（PDF / 图片 / 文本 inline；rar / zip / docx / pptx 附件）；支持「展开全部 / 收起全部」；顶部有统计条、`lib-pku/libpku` 与资料站链接。
     - **资料不在公开仓库 / zip 里**（约 191 MB，版权归原作者）：本机存 `resources/pku/`（`.gitignore` 已忽略）；换电脑用 `tools/fetch_pku_libpku.py` 重下 libpku 的 133 个文件，你给的 3 组需自己带文件夹。
   - **倒计时 + 校历**：当前周次 / 星期、距离期末 / 假期等节点；2026–2027 学年两学期校历（按学校发布图片逐格抄录，周日打头与原表一致；今天金色描边高亮；教学礼拜 / 考试周 / 节假日 / 假期都有标注）。第一、第二学期可切换；底部注明来源与本科生院教学周历链接。
   - **真题 · 练习题**：2026-12-25 本次 GIS 实践考核（回忆版 5 道题 + 参考结果）；公开能查到的资料线索（第三方文库，标明非原卷 / 需付费）；网传“期末试卷”避雷（疑似 AI 模拟卷）；12 道原创练习题（点开看答案）；怎么找更多真题的建议。
   - 数据：校历 / 倒计时 / 真题 / 资料 / 练习题 / 图书馆入口在 `static/examdata.js`；北大资料清单在 `static/pkudata.js`（`tools/build_pkudata.py` 自动扫描 `resources/pku/` 生成）；改文字不用动 `app.js`。

> 湖科大页面是公开信息，**不登录也能看**；学习通 / 知到 / 雨课堂课程需要各自扫码登录；校内数据需要你在独立 Edge 窗口完成一次统一认证登录（学习台不保存密码）。

---

## 四、数据与接口（省流版）

| 数据 | 来源 | 备注 |
| --- | --- | --- |
| 学习通课程列表 | `POST https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata` | 返回 HTML，解析 `.course.learnCourse` 卡片 |
| 任务点进度 | `GET https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/stu-job-info?clazzPersonStr=clazzId_cpi,...` | `jobArray`：完成数 / 总数 / 百分比 |
| 学习通章节目录 | `GET https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse` | 2025–2026 新版选择器：`div.chapter_item[id=cur<knowledgeId>]` 是可学节点；一级章标题在 `catalog_num` + `catalog_name`；完成态看 `icon_yiwanc`，待完成数看 `catalog_points_yi`；`studentstudy` 链接必须带 `oldenc`（章节页不认会轮换的 `enc`） |
| 学习通扫码 | `passport2.chaoxing.com/login` → `createqr` → `getauthstatus` | 关键：`uuid` 绑定在取二维码那次请求的 `JSESSIONID` 上，必须由后端同一会话取图并轮询 |
| 知到扫码 | `user.zhihuishu.com/zhsuser/qrCodeLogin/getLoginQrImg` → `getLoginQrInfo` → `passport.zhihuishu.com/login?pwd=...&service=.../login/gologin` | 知到 App 扫码；`CASLOGC` 解析用户；会话约 24 小时，过期需重扫 |
| 知到课程列表 | `POST onlineservice-api.zhihuishu.com/gateway/t/v1/student/course/share/queryShareCourseInfo`（HOME_KEY 加密，`{status:0,pageNo,pageSize}`）；`/student/queryStudentAICourseList`（`{status:3}`） | 共享课 `result.courseOpenDtos[]`（`secret` 即 `recruitAndCourseId`、进度 `progress`）；AI 课 `rt[]`（`schedule` 进度、`linkUrl`） |
| 知到视频目录 | `studyservice-api.zhihuishu.com/gateway/t/v1/learning/videolist` + `queryStuyInfo`（VIDEO_KEY 加密） | 先 `GET /login/gologin?fromurl=...` 跨站登录；`videoChapterDtos[].videoLessons[].videoSmallLessons[]` 组树；`watchState` 1=完成 2=部分 0=未看 |
| 学习通资料 | `GET mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist?courseid&clazzid&cpi&ut=s`（文件夹加 `dataId&type=1`） | 解析 `ul.dataBody_td`：`dataname/type/id/objectid/url`；文件下载 `li.operate_down a[href]`；无需 enc |
| 学习通作业 | `GET mooc1.chaoxing.com/mooc2/work/list?courseId&classId&cpi&enc=<workEnc>` | **参数驼峰**；enc=`/api/course` 的 `workEnc`；解析 `li[data]`、`p.overHidden2`、`p.status`；进度 `已完成/总数`；自动翻页 |
| 学习通考试 | `GET mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list?courseid&clazzid&cpi` | 解析 `goTest(...)`/`viewExamAnswer(...)`、`TestRelationInfo[examId].limitTime`；只读展示，不自动开始考试 |
| 学习通通知 | `POST notice.chaoxing.com/pc/notice/getNoticeList`（`type=0&notice_type=0&lastValue=<cursor>&sort=0`）；课程须知 `GET mooc2-ans.chaoxing.com/mooc2-ans/mycourse/coursenotices` | 通知中心全账号流，按 `courseName` / attachment.courseId 筛本课程；翻页 `lastValue=lastGetId`；详情页 `notice.chaoxing.com/pc/notice/{id}/detail` |
| 弹题 AI 提示 | 本机 `POST /api/ai/hint`（只允许学习通/知到 origin CORS）；Tampermonkey `GM_xmlhttpRequest` | 只返回「建议答案 + 解析」，不自动选择/提交；题面来自弹窗 iframe/题目容器/手动粘贴 |
| AI 笔记 | 本机 `POST /api/notes/transcribe`（raw 上传）→ faster-whisper 本地；`POST /api/notes/generate` → 现有模型 API | 模型放 `D:\HNUSTStudyHub\models\small`（约 461MB，可配置 `HNUST_NOTES_MODELS`）；长文自动分段；mindmap 输出 Mermaid |
| 雨课堂 | `hnust.yuketang.cn/api/v3/user/login/app-web-pre-info` → `app-web-login`（长轮询）→ `sessionid` → `/v2/api/web/courses/list?identity=2` | 只接课程列表；`qrcode[pil]` 本地生成二维码；动态码验证(50201/50202)会引导去官方网页 |
| 融合门户 | `i.hnust.edu.cn` → CAS → `localStorage.token` + `isLogin`；`/portal-api/*`、`authx-service.../personal/api/v1/personal/user/info` 用 `X-Id-Token` | 由独立 Edge profile 登录一次（`hnust_connect.py`）；只读调用今日日程/周教学周/事件/消息/待办；字段首次登录后校准 |
| 湖科大官网资讯 | `https://www.hnust.edu.cn/` | 解析 `ul.m-list1`（要闻 / 通知）、`ul.m-list4`（讲座） |
| 本科生院通知 | `https://jwc.hnust.edu.cn/` | 解析 `ul.m-list4`（通知）、`ul.m-list1`（学生服务入口） |
| 官网原页 | `https://www.hnust.edu.cn/` | iframe 直接加载；加载失败/变慢会自动提示改用新窗口 |
| 校历 / 考试倒计时 | `static/examdata.js` → `ACADEMIC_CALENDAR`、`EXAM_MILESTONES` | **纯前端常量，无接口**；抄自 2026–2027 学年校历图片（2026-12-25）；按本机日期动态算周次 / 倒计时；以本科生院「教学周历」为准 |
| 真题 / 练习题 / 资料线索 | `static/examdata.js` → `EXAM_2026`、`PAPER_LINKS`、`WARN_PAPERS`、`EXAM_PRACTICE` | 2026-12-25 实践考核回忆版 + 12 道原创题 + 第三方公开链接；不抓取/不缓存原文，不放原卷 PDF 或答题报告 |
| 图书馆 / 知网 / 数据库入口 | `LIBRARY_LINKS`（primary 3 个）+ `QUICK_LINKS` + `hnust.py` 的 `LINKS` | 静态外链：图书馆 `lib.hnust.edu.cn`、中国知网 `cnki.net`、**数据库导航** `wisdom.chaoxing.com/newwisdom/doordatabase/database.html?pageId=358371&wfwfid=1821&websiteId=199346`、CARSI 公众号指南、万方、WebVPN；全文权限以图书馆当年购买为准 |
| 北大资料（本地） | `static/pkudata.js` + `resources/pku/` + 本地路由 `GET /resources/{path}` | 11 组 / 155 份 / 约 191 MB；`tools/build_pkudata.py` 扫描生成清单；**`resources/` 被 `.gitignore` 忽略，不进仓库 / Release zip**；PDF / 图片 / 文本 inline 预览，rar / zip / docx / pptx 等附件下载；带路径穿越防护；libpku 的 133 个文件可用 `tools/fetch_pku_libpku.py` 重下 |

HNUST 资讯缓存在 `data/hnust_cache.json`，30 分钟自动刷新；抓取失败会自动用上次缓存。校历 / 倒计时 / 真题 / 图书馆入口 / 北大资料目录不依赖新后端接口（`/resources` 是本地文件路由），断网也能打开（外链除外）。

---

## 五、目录结构

```
湖科大学习台/
├─ CHANGELOG.md              版本更新日志（v1.0.0 → v1.4.0：新增 / 修复 / 验证 / 升级说明）
├─ server.py                 FastAPI 后端：状态、扫码登录、课程/资讯接口、静态页面、/resources 本机资料路由
├─ chaoxing.py               学习通接口：扫码登录、课程列表、进度、章节目录解析
├─ zhihuishu.py              知到（智慧树）接口：扫码登录、共享课/AI 课列表、视频目录与完成态
├─ notes.py                  AI 笔记：本地 faster-whisper 转写 + 长文分段 + 笔记/Mermaid 思维导图
├─ yuketang.py               雨课堂：App 扫码登录（二维码/长轮询）+ 课程列表
├─ hnust_connect.py          湖科大统一认证：独立 Edge 登录一次 → 保存会话 → 门户只读数据
├─ hnust.py                  湖南科技大学公开页面抓取与解析
├─ static/
│  ├─ index.html             单页应用外壳 + SVG 图标 sprite
│  ├─ style.css              全部样式（松柏绿 + 暖金 + 米白纸感；响应式）
│  ├─ app.js                 原生 JS 单页：hash 路由、扫码轮询、课程/资讯/扩展页签/AI 笔记/雨课堂/校内连接/学习资源
│  ├─ examdata.js            学习资源数据：2026–2027 校历、倒计时节点、本次考核回忆版、资料线索、避雷清单、12 道原创题、图书馆/知网/数据库入口
│  ├─ pkudata.js             v1.4.0 北大资料目录（11 组 / 155 份 / 191 MB；由 tools/build_pkudata.py 扫描生成）
│  ├─ hnust-study-autoplay.user.js  学习通自动播放 + 弹题 AI 提示 Tampermonkey 脚本（刷课助手页下载）
│  ├─ img/                   校徽 logo、校园照片（来自湖南科技大学官网）
│  └─ covers/                学习通课程封面（登录后自动下载缓存）
├─ tools/
│  ├─ fetch_pku_libpku.py    重下 libpku 精选 133 个文件到 resources/pku/libpku/（换电脑用；你给的 3 组需自己带）
│  └─ build_pkudata.py       扫描 resources/pku/ → 重新生成 static/pkudata.js
├─ resources/pku/            **本机北大资料（约 191 MB，.gitignore，不进仓库 / zip）**：你给的 3 组 + libpku 精选
├─ preview/                  界面预览截图（见文末）
├─ data/
│  ├─ session.json           学习通登录 Cookie（敏感！不要转发；登录后生成）
│  ├─ zhs_session.json       知到登录 Cookie（敏感！不要转发；约 24h 过期）
│  ├─ ykt_session.json       雨课堂登录 Cookie（敏感！不要转发）
│  ├─ hnust_session.json     湖科大统一认证会话 storage_state（敏感！不要转发）
│  ├─ hnust_portal_sample.json 融合门户首次登录响应样本（敏感，仅本地适配用）
│  ├─ ai_config.json         用户自备的模型 API 配置 / Key（敏感！设置后生成）
│  ├─ github_cache.json      GitHub 公开资料缓存
│  ├─ hnust_cache.json       湖科大资讯缓存
│  ├─ notes_tmp/             上传音频的临时转写文件（用完即删）
│  ├─ debug/                 章节解析失败时的页面快照（排查用）
│  └─ server.out.log / server.err.log
├─ D:\HNUSTStudyHub\models    本机 faster-whisper 模型（small/base，约 461MB；不在仓库内）
├─ .venv/                    Python 运行环境（基础：fastapi / uvicorn / httpx / lxml / pycryptodome / qrcode / playwright；AI 笔记可选）
├─ 启动.bat                  双击启动（ASCII 安全，内部调用 start.ps1）
├─ start.ps1                 启动逻辑：找/装 Python → 建 venv → 镜像装依赖 → import 校验 → 起服务
├─ 安装AI笔记依赖.bat        可选：装 faster-whisper / av / zhconv（AI 笔记本地转写用）
├─ install_ai_notes.ps1      上面的 PowerShell 安装逻辑（同样支持镜像回退）
├─ 停止服务.bat              双击停止（结束 8792 监听进程）
├─ requirements.txt          基础依赖（轻量，无编译器需求）
├─ requirements-ai-notes.txt 可选 AI 笔记依赖（faster-whisper / av<19 / zhconv）
└─ README.md
```

---

## 六、隐私与安全

- **扫码登录**：不保存学号、密码；登录后的学习通 Cookie 存在本机 `data/session.json`，知到 Cookie 存在 `data/zhs_session.json`，雨课堂 Cookie 存在 `data/ykt_session.json`。这三个都是扫码登录，不需要输入密码。
- **校内统一认证**：`data/hnust_session.json` 保存登录后的 token/cookie（敏感）；通过独立 Edge profile（`%LOCALAPPDATA%\HNUSTStudyHub\edge-profile`）让你本人登录，**不保存密码**、不读取你日常 Edge 的 Cookie。`data/hnust_portal_sample.json` 是首次登录的门户响应样本，仅用于本地字段适配。
- 页面上的头像/封面来自学习通 / 知到 / 雨课堂公开 CDN；抓不到时会用姓名首字/渐变兜底。
- 会话文件相当于登录态：**不要发给别人**；在公共电脑使用完请点退出按钮（知到在详情右侧、雨课堂在页面右上、校内点「断开」）。
- 知到会话有效期约 24 小时（`jt-cas`），过期需重新扫码。不要在同一账号上频繁多开（知到有单点登录/异常检测）。
- **AI 笔记**：音频/视频只在本机转写（faster-whisper，模型在 `D:\HNUSTStudyHub\models`），不会上传；只有转写后的文稿会发给你配置的模型生成笔记。上传的临时文件在转写后立即删除。笔记/思维导图只存在当前页面内存，刷新即清空（可下载 .md）。
- **弹题 AI**：检测到弹题时会把题面文字发给你配置的模型 `/api/ai/hint`；只显示提示，**不会自动选择或提交**。`/api/ai/hint` 只对学习通 / 知到来源开放 CORS。
- `data/ai_config.json` 保存你填的模型 Base URL / 模型名 / API Key（明文，仅本机）；它等同于你的模型账户凭据，**不要发给别人**。不想留就清空该文件或换 Key。AI 对话记录只存在当前页面内存，刷新即清空。
- 学习通 / 知到接口部分**只读取数据**，不做自动签到、自动答题、自动交作业；「刷课助手」是另一个可选脚本（只模拟点击播放/下一节，不篡改接口数据，不自动答题），平台规则禁止刷课、有风控风险，详见第八节。
- 「联系我」页的邮箱、QQ、GitHub 是用户本人提供的公开联系方式；GitHub 资料来自 GitHub 公开 API；留言只在浏览器本地拼成邮件，不经过本工具服务器。
- **学习资源页 / 校历 · 真题**：校历抄自学校发布的 2026–2027 学年校历图片；2026-12-25 GIS 实践考核为**回忆整理**，不放原卷 / 答题报告文件、不放课程原始数据；第三方文库资料只给公开链接（标了「需登录/付费/非原卷」），其版权归原作者/平台；网传“AI 模拟卷”仅作避雷提示。本页内容仅供复习参考，以老师课件与学校通知为准。
- **北大资料（`resources/pku/`）**：你给的 3 组本地资料 + 从 `lib-pku/libpku` 下载的 CS 课程资料，约 191 MB；**只保存在本机，已加入 `.gitignore`，不进 GitHub 仓库 / Release zip / 预览图**（版权归原作者 / 贡献者，libpku 为民间整理、无明确开源许可，仅供个人学习，请勿二次分发；如侵权请联系原仓库）。`/resources/{path}` 只读本机 `resources/` 目录并有路径穿越校验；资料清单 `static/pkudata.js` 只有文件名 / 大小 / 说明，没有文件内容。
- 本工具是个人学习辅助页面，**非湖南科技大学官方站点**；官网内容版权归湖南科技大学所有。
- 仓库与源码中**不包含**任何 Cookie、API Key、手机号或密码；`data/` 目录不会提交到 GitHub。如果自己导出过含登录请求体的 HAR，请只放本机，用完删除并改对应平台密码。

---

## 七、常见问题

**Q：双击 启动.bat 卡在 Python 环境 / pip 装不上？（v1.2.0 已重点修）**
A：先确认是**解压后**再双击（zip 预览里直接点会在 Temp 里运行，脚本会提示退出）。v1.2.0 会自动：找/用 winget 装 Python 3.12 → 建 `.venv`（损坏会重建）→ 用清华镜像（失败换阿里云/官方源）装**基础依赖** → import 校验。基础安装已去掉 `faster-whisper / av / zhconv`，不再需要 C++ 编译器，国内正常 1–2 分钟。仍失败就看窗口最后几行 + `data\setup.log`；手动重试：`.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`。AI 笔记本地转写是单独的 `安装AI笔记依赖.bat`。

**Q：打开 `127.0.0.1:8792` 提示无法访问？**
A：服务没在运行。双击 `启动.bat`；窗口里会显示启动日志，不要关。或者检查 8792 端口是否被占用。

**Q：扫码后一直显示「请用学习通 App 扫一扫」？**
A：确认手机学习通已登录；二维码 4 分钟过期会自动刷新。也可以用浏览器打开 `http://127.0.0.1:8792/` 重新扫码。

**Q：扫码显示成功，但课程没出来 / 章节加载失败？**
A：把页面提示或 `data/debug/` 里生成的 html 文件名发我。学习通页面结构偶尔会改版，需要校准解析规则。

**Q：课程列表没有我新选的课？**
A：登录后重新刷新页面会重新拉取；若还不行，点右上角退出再重新扫码。

**Q：为什么「大学英语1」「26级考勤活动」点进去没有章节？**
A：学习通里这两门课还停在《在线学习诚信承诺书》引导页（`studentcourse` 返回「暂无章节内容」）。按页面提示点「去学习通签承诺书」→ 签完点「开始学习」→ 回到课程页点「我签好了，重试」。若签完仍为空，可能老师把内容放在「任务」等其他栏目，点「在学习通打开」查看即可。

**Q：知到二维码扫了没反应 / 登录后课程没出来？**
A：知到二维码过期较快，页面会自动换新；确认手机知到 App 已登录。若扫码确认后提示「换取登录态失败」或课程列表为空，把页面提示 / `data\server.err.log` 最后几行发我。本项目的知到接口按 2026-12 公开协议实现，第一次用你的账号实测可能还需要校准。

**Q：知到课程点进去没有视频目录？**
A：分享课（`queryShareCourseInfo` 返回的 `secret`）走 `videolist` 可读目录；AI 智慧课程只显示进度、掌握度并跳知到学习页。若分享课读不到，把页面错误提示发我。

**Q：刷课脚本怎么用？安全吗？**
A：打开「刷课助手」下载 `hnust-study-autoplay.user.js`，装好篡改猴后在「添加新脚本」里粘贴保存，再打开学习通章节页点右下角「▶ 自动播放」。它只模拟点击「视频 → 播放 → 下一节」，不改接口数据、不自动选择/提交答案。遇到弹题会暂停并把题目发给 AI 出「建议答案 + 解析」（需自己选、自己交），验证码、测验、未解锁章节会停，需手动处理。**平台规则禁止刷课，自动化有风控/封号风险**，请自己判断；目前只适配学习通。

**Q：AI 笔记上传了没反应 / 转写很慢？**
A：先看页面顶部两个状态：`本地转写就绪 · faster-whisper small` 与 `模型 deepseek-chat`。第一次转写要加载模型（约几秒）；10 分钟音频可能要几分钟，页面会显示「正在转写…」，别关页面。若提示未安装 faster-whisper：重跑 `启动.bat` 会按 requirements 安装（`faster-whisper`、`av<19`、`zhconv`）；模型在 `D:\HNUSTStudyHub\models\small`，没有会自动下载或可在「刷课助手」用 HTTP ASR。webm/mp4 若解码失败，转成 wav 再传。

**Q：点「连接校内」后窗口没出现 / 登录后没数据？**
A：点完应弹出一个独立 Edge 窗口（标题「湖南科技大学统一身份认证」）；若没出现，看 `data/hnust_connect_status.json` 与 `data/server.err.log`。登录后窗口会自动关闭、页面显示「校内已连接」。若只显示已连接但没有日程/消息：这是首次登录字段尚未校准，把 `data/hnust_portal_sample.json` 的情况告诉我（不要发 token/cookie），我来改解析。会话过期时重新点「连接校内」即可（独立 profile 可能免密）。

**Q：雨课堂扫码后提示动态码 / 没登录成功？**
A：雨课堂首扫新设备可能返回 50201/50202（动态码验证/绑定）。按页面提示到 <https://hnust.yuketang.cn/web> 完成一次官方登录，再回「雨课堂」页刷新二维码重扫。目前只接课程列表；课程回放/作业仍在雨课堂官方页。

**Q：AI 设置里「测试连接」失败怎么办？**
A：优先检查 Base URL（多数服务要带 `/v1` 或 `/v3`，智谱是 `/api/paas/v4`）、模型名是否在控制台可用、Key 是否复制完整、账户是否有额度。OpenAI 兼容服务都能用「自定义」；Ollama 本地不需要 Key。错误信息会显示在按钮旁边（如 HTTP 401 / 404 / 余额不足），改完再点测试。

**Q：学习资源 / 校历 / 倒计时 / 真题怎么更新？**
A：校历 / 倒计时 / 真题 / 图书馆入口在 `static/examdata.js` 里改，不用动 `app.js`：`ACADEMIC_CALENDAR`（每学期 `week1Sunday`、`weeks`、`examStart`/`examEnd`、`events`、`activities`）、`EXAM_MILESTONES`（首页倒计时条与「接下来的节点」）；`EXAM_2026`（实践考核回忆版题目/参考要点/链接）、`PAPER_LINKS`（公开资料线索）、`WARN_PAPERS`（避雷）、`EXAM_PRACTICE`（原创题）、`LIBRARY_LINKS`（图书馆 / 知网 / 数据库 / CARSI / 万方 / WebVPN；`primary: true` 的三个是置顶主卡）。**北大资料**清单在 `static/pkudata.js`：增删 `resources/pku/` 里的文件后，跑 `.venv\Scripts\python.exe tools\build_pkudata.py` 自动重建。改完刷新即可（`index.html` 的 `?v=20261225b` 用于破缓存，下次更新可同步改版本号）。倒计时按浏览器本机日期动态算，不用每天改；校历以本科生院「教学周历」为准，考试 / 调休看教务通知。

**Q：北大资料为什么点开 404 / 换电脑后不见了？**
A：北大资料约 191 MB，且版权归原作者，**不在 GitHub 仓库 / Release zip 里**，只在作者本机 `resources/pku/`。把仓库拉到别的电脑后，`static/pkudata.js` 的目录还能看到，但文件需要自己补：
1. **libpku 的 133 个文件**：在项目根目录跑 `.venv\Scripts\python.exe tools\fetch_pku_libpku.py`（约 109 MB，自动重下到 `resources/pku/libpku/`）。
2. **你给的 3 组本地资料**（计算机组织与体系结构 / 周明辉开源讲解 / 北京大学信息科学技术学院资料）：把原文件夹分别拷到 `resources/pku/计算机组织与体系结构`、`resources/pku/周明辉开源讲解`、`resources/pku/北京大学信息科学技术学院资料`。然后刷新即可；如改了文件清单再跑 `tools\build_pkudata.py`。
3. 数据库 / 知网等只是外链，不需要本地文件；全文权限看学校图书馆。

**Q：为什么是本地 `127.0.0.1`，不是公网网址？**
A：学习通 / 知到登录态和浏览记录属于个人隐私。这一版先做「一人一机」本地版；如果以后要给同学一起用，需要再加账号隔离、HTTPS、部署和合规评估。

---

## 八、刷课助手与 AI API

### 自动播放脚本（学习通）

文件：[`static/hnust-study-autoplay.user.js`](static/hnust-study-autoplay.user.js)（v0.2，Tampermonkey 用户脚本，只在 `studentstudy` 章节页运行）。

1. Edge 安装 **篡改猴（Tampermonkey）** 扩展；
2. 打开 <http://127.0.0.1:8792/#/study> → 点「下载脚本」；在篡改猴管理面板「添加新脚本」→ 粘贴 → 保存（或点「复制脚本」再粘贴）；
3. 打开学习通任意课程的**章节页**（`mooc1.chaoxing.com/.../studentstudy...`），右下角出现「湖科大 · 自动播放」面板；
4. 点「▶ 自动播放」：自动点「视频」页签 → 静音播放 → 播完自动进下一节（通过右侧目录点下一节）；面板里可调 1× / 1.25× / 1.5× / 2×、静音、自动下一节、弹题AI、随时停止。
5. 弹题：见下一小节。

**边界（重要）**：
- 只模拟点击播放与切到下一节，**不调用/不篡改进度接口、不伪造学习时长、不自动选择或提交答案、不碰考试**；
- 平台规则禁止刷课，自动化有风控 / 封号风险，是否使用请自行判断；
- 弹题会暂停并显示 AI 提示（需要你自己选、自己交）；验证码、章节测验、未解锁章节仍需手动处理；
- 目前**只适配学习通**；知到的视频目录、46/46 进度已接在知到课程里，暂不做知到自动播放；
- 实测（2026-12-24）：在已完成的 1.1 / 1.2 视频上验证了「自动点视频页签 → 静音 1.5× 播放 → 播完点右侧目录下一节」；未解锁章节会停止。

### 弹题 AI 提示

脚本会监控学习通弹题 iframe（`#popFrameId` / 题目容器）：检测到题目文本（单选/多选/判断、选项 A-D 等）就**暂停视频**，把题面发给本机 `POST /api/ai/hint`（用你在「刷课助手」配置的模型），面板显示：

- **【建议答案】…**
- **【解析】…**

面板上有「✨ AI 提示」按钮（关掉「弹题AI」时可手动点）、「忽略」和「手动粘贴题目问 AI」。**脚本不会自动点选项、不会提交**；提示仅供参考，选哪个、交不交仍由你本人决定。已用注入的合成弹题 + DeepSeek 实测：检测 → 暂停 → 请求 `/api/ai/hint` → 显示「建议答案 + 解析」→ 移除弹题后恢复播放。真实学习通弹题 DOM 尚未触发到（当前账号视频无弹题）；如遇到检测不到，直接用「手动粘贴题目问 AI」。

### 模型 API 设置（用户自备 Key）

页面：「刷课助手」→「模型 API 设置」。支持所有 OpenAI 兼容 `/chat/completions` 的服务：

| 预设 | Base URL | 默认模型 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 豆包（火山方舟） | `https://ark.cn-beijing.volces.com/api/v3` | `doubao-seed-1-6-250615`（可换成你的接入点 ID） |
| 通义千问（阿里云百炼） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` |
| 月之暗面 Kimi | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| 硅基流动 | `https://api.siliconflow.cn/v1` | `deepseek-ai/DeepSeek-V3` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Ollama / 本地模型 | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` |
| 自定义（别的服务） | 自己填 | 自己填 |

- 设置保存在本机 `data/ai_config.json`（含 API Key，**敏感、别转发**）；页面只显示 `sk-…后4位`。
- 「测试连接」会真的发一句「请只回复四个字：连接成功」，返回模型名、耗时与回复。
- 「AI 学习助手」会把你的课程名 / 平台 / 进度一起作为上下文，支持多轮对话；可在「刷课助手」页直接问课程重点、复习计划。
- 兼容性：只要是 OpenAI 格式 `/chat/completions` 的服务都能填「自定义」；模型名以服务商控制台为准（上面是默认示例）。
- 安全：不代理、不保存聊天记录到磁盘（仅当前页面内存）；Key 只用于你本机发出的模型请求。

---

## 九、AI 笔记（录播 / 录屏 → 转写 → 笔记 / 思维导图）

顶部导航 **AI 笔记**（`#/notes`）。实测流程（2026-12-24）：

1. 点「选择音频 / 视频文件」（支持 mp4 / webm / mp3 / m4a / wav / ogg / flac / mov / mkv，≤320MB）；可选课程与标题；
2. 点「上传并转写」→ 文件 raw 上传到本机 `POST /api/notes/transcribe` → **本地 faster-whisper（small, CPU int8）** 转写；音频不出本机；
3. 转写文稿会出现在文本框里（可修改、可手动粘贴文稿）→ 点「用这份文稿生成笔记 & 思维导图」→ `POST /api/notes/generate` → 你配置的模型输出结构化 Markdown + Mermaid 思维导图；
4. 右侧可切「📝 笔记」「🌳 思维导图」（本地树形渲染，不依赖外网 Mermaid）、「Mermaid 源码」；可复制 Markdown / 下载 `.md` / 复制 Mermaid。

**依赖（可选，不装也能启动）**：本地转写需要 `faster-whisper / av<19 / zhconv`，**不在基础安装里**（避免首次启动卡在 pip）。需要时双击 **`安装AI笔记依赖.bat`**，或手动 `.venv\Scripts\python.exe -m pip install -r requirements-ai-notes.txt`。第一次转写会自动下载语音模型（base ≈141MB，small ≈461MB）；模型目录可用环境变量 `HNUST_NOTES_MODELS` 指定（本机为 `D:\HNUSTStudyHub\models`）。没装 faster-whisper 时也可在 `data/asr_config.json` 配 OpenAI 兼容 `/audio/transcriptions`，或直接粘贴文稿只做整理。

实测数据：37s TTS 讲课音频，本地 small 转写 **约 8s / 177 字**；DeepSeek 生成 **约 4s / 1318 字笔记、8 个分支 28 节点**；`mindmap_info.spec_ok=true`。

**限制**：仅实测 WAV；webm/mp3/mp4 走 PyAV 解码（若失败请转 WAV）；真实课堂噪声/口音准确率未验证；转写同音错字由 LLM 结合上下文纠正（可能误改，建议保留原文对照）；长文 >12000 字自动分段（最多 6 段约 72000 字，更长会均匀抽样并在结果标记 `truncated`）；`av` 必须 `<19`（见 requirements）。

---

## 十、联系我（GitHub / 邮箱）

顶部导航最后一页「联系我」+ 页脚入口。

| 方式 | 地址 / 说明 |
| --- | --- |
| GitHub | [github.com/Arecanronglin](https://github.com/Arecanronglin)（Ronglin_Are · 4 个公开仓库；页面只做仓库入口指引，不逐个列出仓库） |
| Gmail（优先） | `arecan114514@gmail.com` |
| QQ 邮箱 | `2319241613@qq.com` |
| QQ | `2319241613`（备注来意） |

- 邮箱、GitHub 链接、QQ 号都能**一键复制**；每个邮箱有「写邮件」`mailto:` 按钮。
- 页面上有「快速留言」：填称呼 / 选收件人 / 选模板（Bug 反馈、功能建议、打个招呼）→ 一键「用邮件客户端发送」「Gmail 网页写」「QQ 邮箱网页写」或「复制邮件内容」。内容只在浏览器本地拼成邮件，**不上传本工具服务器**。
- GitHub 资料：`GET /api/github`（`https://api.github.com/users/Arecanronglin`，缓存到 `data/github_cache.json`）；页面只展示头像、昵称、仓库数和跳转入口，不拉取/不列出仓库列表。请求公开资料时因本机 Python CA 链问题用了 `verify=False`，不发送任何凭据。
- 联系方式是用户本人提供的公开信息；如要换邮箱 / GitHub，改 `static/app.js` 顶部的 `CONTACT` 常量即可。
- 联系页顶部与全站页脚写明：**本项目是「北京大学 All in One 改」**（基于 [PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)，MIT）。

---

## 十一、湖科大校内系统（智慧学工 / WebVPN / 融合门户 / 教务）

「湖科大官网 → 校内系统」现在有两种用法：**① 顶部「连接校内」**——打开独立 Edge 登录窗口，你本人登录一次统一认证，学习台保存会话并读取融合门户只读数据；**② 下面四个官方入口**仍可新标签直接打开。研究结论（2026-12-24 只读实测 + 静态分析）：

| 系统 | 认证 | 能否 iframe | 要接数据需要什么 |
| --- | --- | --- | --- |
| 融合门户 `i.hnust.edu.cn/portal` | 统一身份认证 CAS（`cas-i.hnust.edu.cn`） | 入口可嵌，CAS 登录页 `DENY`，不能内嵌登录 | `Cookie: isLogin` + `X-Id-Token`（或 localStorage token） |
| 智慧学工 `xgxt.hnust.edu.cn` | CAS | 游客页可嵌，登录跳 CAS 不可 | 登录后 Cookie：`JSESSIONID`(Path=/xsfw)、`_WEU`、`route` 等 |
| WebVPN `webvpn.hnust.edu.cn` | 网瑞达 Wengine + 代理 CAS + 浏览器指纹 | 代理 CAS `SAMEORIGIN`，不能跨域嵌 | `wengine_vpn_ticketwebvpn_hnust_edu_cn` Cookie |
| 教务 `kdjw.hnust.edu.cn` | `sso.jsp` 跳 CAS（不是 i） | 原生登录页可嵌，但登录仍跳 CAS | 登录后 Cookie / HAR |

**为什么不直接内嵌登录**：CAS 登录页返回 `X-Frame-Options: DENY`，WebVPN 还要过浏览器指纹；强行 iframe 会白屏或登录失败。这是平台安全设计，不建议绕过。

### 连接校内（统一认证会话）

- 点「**连接校内（打开 Edge 登录）**」→ 后端启动 `hnust_connect.py`，用**独立 Edge 持久化 profile**（`%LOCALAPPDATA%\HNUSTStudyHub\edge-profile`）打开 `https://i.hnust.edu.cn/`，自动跳 `cas-i.hnust.edu.cn`。
- 你在窗口里**自己登录**（账号密码 / 手机动态码 / 企业微信 / 扫码均可）；学习台不读不存密码、不碰你日常 Edge 的 Cookie。
- 登录成功判定：`i.hnust.edu.cn` 上 `localStorage.token` 非空且 cookie 含 `isLogin`；随后保存 `data/hnust_session.json` 并关闭窗口。
- 会话保存后，`GET /api/hnust/portal` 用 `X-Id-Token`（原始 JWT，不是 Bearer）+ `X-Device-Info/X-Terminal-Info: PC` 只读调用：
  - `authx-service-i.hnust.edu.cn/personal/api/v1/personal/user/info`（用户信息）
  - `i.hnust.edu.cn/portal-api/v1/calendar/share/schedule/getTodaySchedule`、`getWeekOfTeaching`、`getEvents`（今日/近期日程）
  - `message-service-i.hnust.edu.cn/.../listMessageRecordIsReadCount`（未读数）
  - `transaction-i.hnust.edu.cn/ttc/v1/transaction/myTodo`（待办，参数待实登核对）
- 页面会显示「校内已连接」+ 能解析出的姓名 / 未读数 / 今日日程 / 待办，并给出「打开融合门户 / 成绩查询 / 智慧学工」的同会话 SSO 链接。原始响应保存在 `data/hnust_portal_sample.json`（敏感，仅本地适配用）。
- **当前状态**：登录窗口、状态轮询、会话保存、token 读取、门户接口调用都已实现并通过到 CAS 页面 / 未登录接口的实测；**真实登录后的响应字段与 TTC/消息参数尚未验证**（需要你本人首次登录一次）。首次登录后可能还要按真实响应微调日程/待办解析；若只拿到「已连接」没有数据，点「刷新数据」并把现象告诉我，我再校准。
- **智慧学工 / 教务 / WebVPN**：它们的登录页 CAS 禁 iframe，所以仍用新标签官方入口；同一独立 profile 下（点连接后打开的 Edge 窗口已关闭，profile 保留）可再自动带登录态，但学工待办/请假、教务成绩/课表的页面与接口仍需登录后逐个核对，首版不承诺；WebVPN 另有浏览器指纹与独立票据，首版不做，入口保留。
- **为什么不用 HAR 了**：你不必再手工导 HAR；独立 Edge 登录一次即可。若某些字段/接口需要更细的抓包，可再看 `hnust_portal_sample.json`。

> 当前版本没有自动登录湖科大统一身份认证，也没有保存任何 HNUST 密码；登录由你本人在独立 Edge 窗口完成。

---

## 十二、雨课堂（App 扫码 + 课程列表）

顶部导航 **雨课堂**（`#/ykt`）。接入 `hnust.yuketang.cn`（湖科大 Pro 租户，失败兜底 `www.yuketang.cn`）：

- 扫码：`GET /api/v3/user/login/app-web-pre-info` 取 `qrContent/token` → 后端用 `qrcode[pil]` 本地生成 570×570 PNG → 前端展示；`POST /api/v3/user/login/app-web-login {"token"}` 长轮询（后端每次 7s，前端续轮询）→ 成功写 `sessionid`（`data/ykt_session.json`）→ `GET /api/v3/user/basic-info` 校验 → `GET /v2/api/web/courses/list?identity=2`。
- 页面：未登录 → 蓝色雨课堂扫码面板；已登录 → 账号 + 课程卡片（名称/班级/教师/学校，卡片跳雨课堂官方页）+「刷新课程」「退出雨课堂」。
- 实测：二维码生成（hnust 与 www 均通）、长轮询 7s 返回 waiting、无 session 课程接口抛 `YktAuthError`；**真实扫码成功/课程字段待你本人扫一次验证**。
- 首次扫可能触发 `50201/50202`（动态码验证 / 绑定设备）：页面会提示去 <https://hnust.yuketang.cn/web> 完成一次，再回来重新扫码。
- 目前只做 **课程列表**；回放、作业、公告、微信扫码未接。雨课堂**不是**学校统一认证，需要单独用雨课堂 App 扫码。

---

## 十三、界面预览

> 以下截图均为 2026-12-24 / 12-25 真实数据界面（预览里的账号名已替换为「同学」，不暴露真名）：学习通 6 门、知到 1 门、高数B 资料 39 / 作业 19 / 考试 2 / 通知 32；AI 笔记用 37s 测试音频生成；**2026-12-25 新增学习资源页（原「校历·真题」，图 21–25）：图书馆 / 知网 / 数据库置顶 + 北大资料 155 份 + 校历 / 倒计时 / 真题练习；首页快捷跳转 14 项（含图书馆 / 知网）**。

| 首页（未登录 · 扫码区） | 首页（已登录 · 快捷跳转 / 双平台课程 / 考试倒计时 · 2026-12-25 更新） |
| --- | --- |
| ![首页未登录](preview/01-home-logged-out.png) | ![首页已登录](preview/02-home-logged-in.png) |

| 学习资源页顶部：图书馆 / 中国知网 / 数据库置顶 | 北大资料 · 计算机系统导论（展开文件） |
| --- | --- |
| ![学习资源顶部](preview/24-resources-top.png) | ![北大资料](preview/25-pku-ics.png) |

| 学习资源页（全页：图书馆·知网·数据库 → 北大资料 → 倒计时·校历 → 真题·练习） | 手机端 · 学习资源 |
| --- | --- |
| ![学习资源页](preview/21-exam-full.png) | ![手机端学习资源](preview/22-exam-mobile.png) |

| 湖科大官网 · 常用入口（新增 图书馆 / 中国知网） |
| --- |
| ![常用入口](preview/23-hnust-portal.png) |

| 我的课程（全部 · 学习通 + 知到） | 学习通课程详情 · 章节目录（真实 53 节） |
| --- | --- |
| ![我的课程](preview/03-courses.png) | ![课程详情](preview/04-course-detail.png) |

| 课程扩展 · 作业页签（高数B：19 条 13 完成 / 6 未交） | 知到课程详情 · 46 个视频 / 12 章（真实数据） |
| --- | --- |
| ![作业页签](preview/16-course-works.png) | ![知到课程详情](preview/13-zhs-detail.png) |

| AI 笔记 · 转写 + 结构化笔记（37s 音频 → 1318 字） | AI 笔记 · 思维导图（树形渲染，8 分支 28 节点） |
| --- | --- |
| ![AI 笔记](preview/17-notes.png) | ![思维导图](preview/18-mindmap.png) |

| 雨课堂 · App 扫码登录页 | 校内系统 · 连接校内（独立 Edge 登录一次） |
| --- | --- |
| ![雨课堂](preview/19-ykt.png) | ![连接校内](preview/20-hnust-connect.png) |

| 刷课助手 · 自动播放 + 弹题 AI + 模型 API + AI 助手 | 知到课程详情 · 46 个视频 / 12 章（真实数据） |
| --- | --- |
| ![刷课助手](preview/14-study-helper.png) | ![知到课程详情](preview/13-zhs-detail.png) |

| 联系我 · GitHub + 邮箱 + 快速留言 + 求 Star |
| --- |
| ![联系我](preview/15-contact.png) |

| 湖科大官网 | 官网原页站内浏览 |
| --- | --- |
| ![湖科大官网](preview/05-hnust.png) | ![官网原页](preview/06-official-view.png) |

| 手机端首页 | 手机端课程详情 |
| --- | --- |
| ![手机端首页](preview/07-mobile-home.png) | ![手机端详情](preview/08-mobile-detail.png) |

| 未签承诺书的课程提示（大学英语1 / 26级考勤活动） | 校内系统入口（融合门户 / 智慧学工 / WebVPN / 教务） |
| --- | --- |
| ![承诺书提示](preview/09-promise-page.png) | ![校内系统](preview/10-internal-systems.png) |

| 知到连接页（`#/zhs`，知到 App 扫码） |
| --- |
| ![知到连接页](preview/11-zhs-connect.png) |

### 关于「enc 校验失败」的修复（2026-12-24）

学习通课程首页的 `enc` 是**会轮换的**；`studentstudy` 章节页认的是 `oldenc`（或 `studentcourse` 页面里的隐藏 `enc`）。
最初章节链接误用了会轮换的 `enc`，所以点进去显示「温馨提示 · enc校验失败」。现在章节链接改用 `oldenc` / `studentcourse` 的隐藏 `enc`，实测 4 门有章节的课程全部返回正常「学生学习页面」。

### 关于两门提示「签承诺书」的课程

`大学英语1`、`26级考勤活动` 目前在学习通里还停在《在线学习诚信承诺书》页面（`studentcourse` 返回「暂无章节内容」）。
页面会给出「去学习通签承诺书」按钮；签完点「开始学习」后回到课程页点「我签好了，重试」即可。若签完仍无章节，说明老师把内容放在「任务」等其他栏目——可直接用「在学习通打开」。

---

## 十四、参考

- 湖南科技大学官网：<https://www.hnust.edu.cn/> ｜ 本科生院：<https://jwc.hnust.edu.cn/>
- 知到（智慧树）学生端协议参考（2026-10 ~ 2026-12 仍可用的公开项目）：
  - [pjm314159/zhs](https://github.com/pjm314159/zhs)（PyPI 0.2.1：扫码登录、共享课/AI 课、videolist/queryStuyInfo）
  - [eplayn/zhihuishu-protocol-research](https://github.com/eplayn/zhihuishu-protocol-research)（登录链路、加密、接口清单）
  - [flyingpig233-cpu/hust-course-hack](https://github.com/flyingpig233-cpu/hust-course-hack)（2026-11 实测的课程列表参数）
- 湖科大统一认证 / WebVPN 调研：公开页面与 JS 静态分析 + 只读请求实测（2026-12-24）；参考 [网瑞达 WebVPN 逆向项目](https://github.com/webvpn2vpn/webvpn2vpn-hnust-desktop)（其 README 注明真实账号登录未验证）。
- 学习通学生端接口（章节解析、参数流程）参考了 2026-12 仍可用的公开项目：
  - [DanMo661/xuexitong-cli](https://github.com/DanMo661/xuexitong-cli)
  - [ZhaoXiTurtle/XXT_download_courseware](https://github.com/ZhaoXiTurtle/XXT_download_courseware)
  - [inkborne/cxstudy](https://github.com/inkborne/cxstudy)
- 扫码登录流程（`createqr` → `getauthstatus`，uuid 与 JSESSIONID 绑定）参考了 [XXT_download_courseware issue #2](https://github.com/ZhaoXiTurtle/XXT_download_courseware/issues/2)。
- 改造基础：[Suiseiseki-2016/PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)（北京大学 All in One，MIT 协议）。本项目是它的湖科大改版：保留纯本地 / BYOK 产品思路，湖科大页面、学习通 / 知到接口、刷课助手与界面为重新实现，不含北大专属配置。

---

## 十五、许可

本项目采用 [MIT License](LICENSE) 开源。

- Copyright (c) 2026 PKU All in One Contributors（原项目）
- Copyright (c) 2026 Ronglin_Are（HNUST Study Hub 湖科大改版）

本项目是「北京大学 All in One 改」：基于 [PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)（MIT）改造；湖科大官网 / 教务 / 学习通 / 知到适配、刷课助手与界面为新增或重写，不含北大专属登录凭据或配置。学习通、知到、湖南科技大学等名称与内容版权归各自权利人所有；本项目为非官方个人学习辅助工具，使用前请阅读并遵守各平台规则。
