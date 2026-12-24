# 湖科大学习台 · HNUST Study Hub

> 湖南科技大学学生的本地一站式学习门户：**湖科大官网 / 本科生院资讯 + 学习通 + 知到（智慧树）在学课程**，一个页面全看完。

本项目是 **北京大学 All in One 改**：在开源项目 [PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)（北京大学教学网学习工作台，MIT 协议）的基础上，沿用其纯本地、自备 API Key 的思路，把北大 IAAA 登录与 Blackboard 取数换成了 **湖南科大公开页面抓取 + 学习通 / 知到学生端扫码登录与课程接口**，界面与交互按湖科大重做；并新增了湖科大校内系统入口、首页快捷跳转、刷课助手与「联系我」页。

---

## 一、现在能做什么

| 模块 | 状态 | 说明 |
| --- | --- | --- |
| 学习通扫码登录 | ✅ | 用手机学习通 App 扫码确认；无需在网页里输入账号密码 |
| 知到（智慧树）扫码登录 | ✅ 已实测 | 用手机知到 App 扫码；会话约 24 小时，过期重扫 |
| 我的课程（统一） | ✅ | 学习通 6 门 + 知到 1 门放同一网格；卡片带平台标识；支持 全部 / 学习通 / 知到 筛选与统一搜索 |
| 顶部导航 | ✅ | 首页 / **学习通课程** / **知到课程** / **刷课助手** / 湖科大官网 / **联系我**；点平台直达对应课程 |
| 联系我 | ✅ | 独立「联系我」页：GitHub 主页（@Arecanronglin / Ronglin_Are，**只给仓库入口，不逐条列仓库**）+ 两个邮箱（Gmail / QQ 邮箱）+ QQ 号；支持一键复制、写邮件、快捷留言模板、Gmail / QQ 邮箱网页写信、复制邮件内容 |
| 学习通章节目录 | ✅ | 13 章 / 53 节（创业导论），含分组、已完成 / 待完成 / 未解锁状态；点击章节跳学习通官方页面 |
| 知到课程目录 | ✅ 已实测 | 实测《中国近现代史纲要：专题及问题》：12 章 / 46 个视频，学习进度 81%，46/46 已完成；含时长与完成态（`watchState`）。AI 智慧课程显示进度/掌握度、跳知到学习页 |
| 首页快捷跳转 | ✅ | 请假（智慧学工）、占教室（教务教室借用）、成绩查询、学生课表、考试安排、课程评价、创新学分、教学周历、智慧学工、WebVPN、融合门户、教务系统 |
| 刷课助手（自动播放脚本） | 🧪 已写好并实测核心流程 | 学习通章节自动播放：自动点「视频」→ 静音播放 → 播完自动下一节；可调 1×/1.25×/1.5×/2×。**只模拟点击，不伪造进度、不自动答题**；仅支持学习通，有风控风险 |
| 模型 API 设置 + AI 学习助手 | ✅ | 用户自备 Key；预设 DeepSeek、豆包（火山方舟）、通义千问、智谱、月之暗面 Kimi、硅基流动、OpenAI、Ollama、自定义 OpenAI 兼容；可测试连接、结合课程进度聊天 |
| 湖科大官网 | ✅ | 校本部官网要闻、通知公告、学术讲座、学校简介、校训、关键数据 |
| 本科生院通知 | ✅ | 抓取 jwc.hnust.edu.cn 的评教、考试、选课等通知（已过滤潇湘学院/纯教师通知） |
| 校内系统入口 | ✅ | 融合门户、智慧学工、WebVPN、教务系统、图书馆等官方直达（新标签页） |
| 教务服务 & 常用入口 | ✅ | 成绩查询、个人课表、考试安排、课程评价、教务系统、融合门户、图书馆等直达链接 |
| 官网原页浏览 | ✅ | 「湖科大官网」页面内嵌 `https://www.hnust.edu.cn/`，可直接在站内浏览官网 |
| 搜索 | ✅ | 我的课程页按课程名 / 老师 / 学校即时搜索（跨学习通 + 知到） |
| 本地会话 | ✅ | 学习通 `data/session.json`、知到 `data/zhs_session.json`；重启服务不需要重新扫码；可分别退出 |
| 移动端 | ✅ | 手机宽度下自动单列排版 |

### 还没做 / 下一步

- **湖科大校内系统深度接入**：融合门户 / 智慧学工 / 教务 / WebVPN 都走 `cas-i.hnust.edu.cn` 统一身份认证，登录页 `X-Frame-Options: DENY`，不能直接 iframe 登录。目前是官方入口直达；要免登/抓数据需要你登录后的 HAR 会话（见「校内系统」一节）
- 学习通的 **课程资料、作业、考试、通知** 列表（接口已调研，接下来接）
- 知到的 **作业 / 考试 / 见面课**，以及知到的自动播放（目前自动播放只适配学习通；知到课程 46/46 已看完）
- 自动播放脚本的 **弹题 AI 提示**：目前遇到弹题/验证码/测验只提示你手动处理，不会自动答题
- **雨课堂** 等其他平台
- 录播 / 录屏 → 语音转写 → AI 课程笔记、思维导图（可以借鉴北京大学 All in One 的通用思路）
- 多学生同时使用（当前是「一人一机」的本地工具；要公开部署需做账号隔离与合规评估）

---

## 二、怎么打开

**GitHub 仓库：** <https://github.com/Arecanronglin/hnust-study-hub>（MIT 协议 · 欢迎 Star / Issue / PR）

**直接下载打包版：** [hnust-study-hub-v1.0.0.zip](https://github.com/Arecanronglin/hnust-study-hub/releases/download/v1.0.0/hnust-study-hub-v1.0.0.zip)（Release v1.0.0，约 7 MB；解压后双击 `启动.bat`）

### 从 GitHub 克隆（新电脑）

```powershell
git clone https://github.com/Arecanronglin/hnust-study-hub.git
cd hnust-study-hub
.\启动.bat
```

首次启动会自动创建 `.venv` 并 `pip install -r requirements.txt`（需要 Python 3.11+ 与网络）。启动后打开 <http://127.0.0.1:8792/>。

### 本机已部署时

1. 双击文件夹里的 **`启动.bat`**（如果服务已在运行，它会直接打开浏览器）。
2. 浏览器自动打开 `http://127.0.0.1:8792/`。
3. 关闭服务：双击 **`停止服务.bat`**，或者关闭 `启动.bat` 的黑窗口。

> 仓库里**不包含**任何登录态 / API Key / 缓存：`data/` 整个目录在 `.gitignore` 里，学习通与知到需要各自扫码登录，模型 API 由使用者自己填。仓库只带界面预览截图（已做隐私打码）与源码。

---

## 三、使用流程（重点）

1. 打开首页：顶部导航是 **首页 / 学习通课程 / 知到课程 / 刷课助手 / 湖科大官网**；右上角「扫码登录」或首页「我的课程」区域都有二维码。
2. 打开手机 **学习通 App → 右上角扫一扫** → 扫页面二维码 → 手机上点「确认登录」。
   - 页面会自动轮询，约 1–2 秒后提示「登录成功」，并同步出你的课程。
   - 二维码过期（约 4 分钟）会自动换新；也可以点「刷新二维码」。
3. 课程会以卡片形式出现（6 门学习通课：大学生创业导论、玩转AIGC、26级考勤活动、大学英语1、中国近现代史纲要、高等数学B）。卡片左上角有「学习通」标识。
4. **连接知到（已实测）**：首页学习通课程下方（或「知到课程」页）有青绿色的「知到 · 智慧树 扫码登录」面板；用 **知到 App → 扫一扫** 扫码确认即可。也可以直接打开 <http://127.0.0.1:8792/#/zhs>。
   - 目前知到已同步到《中国近现代史纲要：专题及问题》（刘正妙，81%，12 章 / 46 个视频，46/46 已完成）。
   - 知到会话约 24 小时，过期后页面会提示重新扫码；在知到课程详情右侧有「退出知到登录」。
   - 顶部「学习通课程」「知到课程」分别直达两个平台的课程；「我的课程」的所有课程页仍可切「全部 / 学习通 / 知到」标签。
5. 点任意课程 → 课程详情页：
   - 学习通：封面、教师、学校、任务点进度、「在学习通打开」；左侧 **课程章节目录**（13 章 / 53 节；按章分组；绿色 ✓ = 已完成；橙色 = 待完成任务点；锁 = 未解锁）；点章节在新标签页打开学习通官方章节页。
   - 知到：封面、教师、学校、学习进度、「在知到打开」；左侧 **课程目录**（12 章 / 46 个视频；含时长、已完成状态）；点视频在新标签页打开知到官方学习页。
   - 右侧：课程信息、原页面入口、退出/小提示。
6. **首页快捷跳转**：横幅下面新增一排快捷入口：**请假**（智慧学工）、**占教室**（教务 · 教室借用申请）、成绩查询、学生课表、考试安排、课程评价、创新学分、教学周历、智慧学工、WebVPN、融合门户、教务系统，全部新标签直达官方系统。
7. **刷课助手**（顶部导航）：自动播放学习通章节视频的小脚本 + 自备 API 的 AI 学习助手。用法见下文「刷课助手与 AI API」。
8. **联系我**（顶部导航）：我的 GitHub（@Arecanronglin）、邮箱 `arecan114514@gmail.com` / `2319241613@qq.com`、QQ `2319241613`；支持一键复制邮箱、直接写邮件、快捷留言模板、Gmail / QQ 邮箱网页写信；页脚也有 GitHub 和「联系我」入口。
9. 顶部导航切到 **湖科大官网**：
   - 校园要闻、通知公告、学术讲座、本科生院通知
   - 教务服务（成绩 / 课表 / 考试 / 评教…）
   - **湖科大 · 校内系统**：融合门户、智慧学工、WebVPN、教务系统（新标签打开；详见下文）
   - 常用入口（官网 / 融合门户 / 教务系统 / 本科生院 / 图书馆 / 校园风光 / 校园地图 / 校历 / 智慧学工 / WebVPN）
   - 页面下方 **官网原页 · 站内浏览**：真实加载 `www.hnust.edu.cn` 首页，可以直接在站内看官网。

> 湖科大页面是公开信息，**不登录也能看**；学习通 / 知到课程需要各自扫码登录后才能看。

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
| 湖科大官网资讯 | `https://www.hnust.edu.cn/` | 解析 `ul.m-list1`（要闻 / 通知）、`ul.m-list4`（讲座） |
| 本科生院通知 | `https://jwc.hnust.edu.cn/` | 解析 `ul.m-list4`（通知）、`ul.m-list1`（学生服务入口） |
| 官网原页 | `https://www.hnust.edu.cn/` | iframe 直接加载；加载失败/变慢会自动提示改用新窗口 |

HNUST 资讯缓存在 `data/hnust_cache.json`，30 分钟自动刷新；抓取失败会自动用上次缓存。

---

## 五、目录结构

```
湖科大学习台/
├─ server.py                 FastAPI 后端：状态、扫码登录、课程/资讯接口、静态页面
├─ chaoxing.py               学习通接口：扫码登录、课程列表、进度、章节目录解析
├─ zhihuishu.py              知到（智慧树）接口：扫码登录、共享课/AI 课列表、视频目录与完成态
├─ hnust.py                  湖南科技大学公开页面抓取与解析
├─ static/
│  ├─ index.html             单页应用外壳 + SVG 图标 sprite
│  ├─ style.css              全部样式（松柏绿 + 暖金 + 米白纸感；响应式）
│  ├─ app.js                 原生 JS 单页：hash 路由、扫码轮询、课程/资讯渲染、刷课助手 & AI 对话
│  ├─ hnust-study-autoplay.user.js  学习通自动播放 Tampermonkey 脚本（刷课助手页下载）
│  ├─ img/                   校徽 logo、校园照片（来自湖南科技大学官网）
│  └─ covers/                学习通课程封面（登录后自动下载缓存）
├─ preview/                  界面预览截图（见文末）
├─ data/
│  ├─ session.json           学习通登录 Cookie（敏感！不要转发；登录后生成）
│  ├─ zhs_session.json       知到登录 Cookie（敏感！不要转发；约 24h 过期）
│  ├─ ai_config.json         用户自备的模型 API 配置 / Key（敏感！设置后生成）
│  ├─ github_cache.json      GitHub 公开资料 / 仓库缓存
│  ├─ hnust_cache.json       湖科大资讯缓存
│  ├─ debug/                 章节解析失败时的页面快照（排查用）
│  └─ server.out.log / server.err.log
├─ .venv/                    Python 运行环境（fastapi / uvicorn / httpx / lxml / pycryptodome）
├─ 启动.bat                  双击启动（ASCII 安全，内部调用 start.ps1）
├─ start.ps1                 启动逻辑：检测服务 / 首次建环境 / 打开浏览器 / 起服务
├─ 停止服务.bat              双击停止（结束 8792 监听进程）
├─ requirements.txt
└─ README.md
```

---

## 六、隐私与安全

- **扫码登录**：不保存学号、密码；登录后的学习通 Cookie 存在本机 `data/session.json`，知到 Cookie 存在 `data/zhs_session.json`。
- 页面上的头像/封面来自学习通 / 知到公开 CDN；抓不到时会用姓名首字/渐变兜底。
- 这两个会话文件相当于登录态：**不要发给别人**；在公共电脑使用完请点右上角退出按钮，知到可在知到课程详情右侧「退出知到登录」。
- 知到会话有效期约 24 小时（`jt-cas`），过期需重新扫码。不要在同一账号上频繁多开（知到有单点登录/异常检测）。
- `data/ai_config.json` 保存你填的模型 Base URL / 模型名 / API Key（明文，仅本机）；它等同于你的模型账户凭据，**不要发给别人**。不想留就清空该文件或换 Key。AI 对话记录只存在当前页面内存，刷新即清空。
- 学习通 / 知到接口部分**只读取数据**，不做自动签到、自动答题、自动交作业；「刷课助手」是另一个可选脚本（只模拟点击播放/下一节，不篡改接口数据，不自动答题），平台规则禁止刷课、有风控风险，详见第八节。
- 「联系我」页的邮箱、QQ、GitHub 是用户本人提供的公开联系方式；GitHub 资料来自 GitHub 公开 API；留言只在浏览器本地拼成邮件，不经过本工具服务器。
- 本工具是个人学习辅助页面，**非湖南科技大学官方站点**；官网内容版权归湖南科技大学所有。
- 仓库与源码中**不包含**任何 Cookie、API Key、手机号或密码；`data/` 目录不会提交到 GitHub。如果自己导出过含登录请求体的 HAR，请只放本机，用完删除并改对应平台密码。

---

## 七、常见问题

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
A：打开「刷课助手」下载 `hnust-study-autoplay.user.js`，装好篡改猴后在「添加新脚本」里粘贴保存，再打开学习通章节页点右下角「▶ 自动播放」。它只模拟点击「视频 → 播放 → 下一节」，不改接口数据、不自动答题。**平台规则禁止刷课，自动化有风控/封号风险**，请自己判断；遇到弹题、验证码、测验、未解锁章节会停，需要手动处理。目前只适配学习通。

**Q：AI 设置里「测试连接」失败怎么办？**
A：优先检查 Base URL（多数服务要带 `/v1` 或 `/v3`，智谱是 `/api/paas/v4`）、模型名是否在控制台可用、Key 是否复制完整、账户是否有额度。OpenAI 兼容服务都能用「自定义」；Ollama 本地不需要 Key。错误信息会显示在按钮旁边（如 HTTP 401 / 404 / 余额不足），改完再点测试。

**Q：为什么是本地 `127.0.0.1`，不是公网网址？**
A：学习通 / 知到登录态和浏览记录属于个人隐私。这一版先做「一人一机」本地版；如果以后要给同学一起用，需要再加账号隔离、HTTPS、部署和合规评估。

---

## 八、刷课助手与 AI API

### 自动播放脚本（学习通）

文件：[`static/hnust-study-autoplay.user.js`](static/hnust-study-autoplay.user.js)（v0.1，Tampermonkey 用户脚本，只在 `studentstudy` 章节页运行）。

1. Edge 安装 **篡改猴（Tampermonkey）** 扩展；
2. 打开 <http://127.0.0.1:8792/#/study> → 点「下载脚本」；在篡改猴管理面板「添加新脚本」→ 粘贴 → 保存（或点「复制脚本」再粘贴）；
3. 打开学习通任意课程的**章节页**（`mooc1.chaoxing.com/.../studentstudy...`），右下角出现「湖科大 · 自动播放」面板；
4. 点「▶ 自动播放」：自动点「视频」页签 → 静音播放 → 播完自动进下一节（通过右侧目录点下一节）；面板里可调 1× / 1.25× / 1.5× / 2×、静音、自动下一节、随时停止。

**边界（重要）**：
- 只模拟点击播放与切到下一节，**不调用/不篡改进度接口、不伪造学习时长、不自动答题、不碰考试**；
- 平台规则禁止刷课，自动化有风控 / 封号风险，是否使用请自行判断；
- 遇到弹题、验证码、章节测验、未解锁章节会停下来提示，需要你手动处理（脚本只负责视频）；
- 目前**只适配学习通**；知到的视频目录、46/46 进度已接在知到课程里，暂不做知到自动播放；
- 实测（2026-12-24）：在已完成的 1.1 / 1.2 视频上验证了「自动点视频页签 → 静音 1.5× 播放 → 播完点右侧目录下一节」；未解锁章节会停止。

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

## 九、联系我（GitHub / 邮箱）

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

## 十、湖科大校内系统（智慧学工 / WebVPN / 融合门户 / 教务）

页面上的「湖科大 · 校内系统」目前是 **官方入口直达（新标签页）**。研究结论（2026-12-24 只读实测）：

| 系统 | 认证 | 能否 iframe | 要接数据需要什么 |
| --- | --- | --- | --- |
| 融合门户 `i.hnust.edu.cn/portal` | 统一身份认证 CAS（`cas-i.hnust.edu.cn`） | 入口可嵌，CAS 登录页 `DENY`，不能内嵌登录 | `Cookie: isLogin` + `X-Id-Token`（或 localStorage token） |
| 智慧学工 `xgxt.hnust.edu.cn` | CAS | 游客页可嵌，登录跳 CAS 不可 | 登录后 Cookie：`JSESSIONID`(Path=/xsfw)、`_WEU`、`route` 等 |
| WebVPN `webvpn.hnust.edu.cn` | 网瑞达 Wengine + 代理 CAS + 浏览器指纹 | 代理 CAS `SAMEORIGIN`，不能跨域嵌 | `wengine_vpn_ticketwebvpn_hnust_edu_cn` Cookie |
| 教务 `kdjw.hnust.edu.cn` | `sso.jsp` 跳 CAS（不是 i） | 原生登录页可嵌，但登录仍跳 CAS | 登录后 Cookie / HAR |

**为什么不直接内嵌登录**：CAS 登录页返回 `X-Frame-Options: DENY`，WebVPN 还要过浏览器指纹；强行 iframe 会白屏或登录失败。这是平台安全设计，不建议绕过。

**想把这些也接成「学习台里直接看」**：需要你**已经登录**的会话，最省事是给我一份 HAR：
1. 在 Edge 里打开 <https://i.hnust.edu.cn/> 登录融合门户（学号 + 密码 / 手机动态码 / 扫码均可）；
2. 再依次打开一次智慧学工、教务、WebVPN；
3. F12 → Network → 勾「保留日志」→ 清空记录（Ctrl+L）→ 重新点开上述页面各一次 → 导出 **含敏感数据的 HAR**（设置→偏好设置→网络→允许生成包含敏感数据的 HAR；导出时选「包含敏感数据」）；
4. 文件只放本机，把路径发我。**不要发账号密码**；HAR 含登录态，处理完可删。
5. 告诉我先接哪个：智慧学工（待办 / 通知 / 事务）、教务（成绩 / 课表 / 考试）、还是 WebVPN 内网入口。

> 当前版本没有自动登录湖科大统一身份认证，也没有保存任何 HNUST 密码。CAS 支持扫码，但需要先用手机「湖南科大 APP / 企业微信」扫；如要做成学习台里的二维码登录，也可以再研究（登录页在扫码流程上仍可能被 CAS 拒绝嵌入）。

---

## 十一、界面预览

> 以下截图均为 2026-12-24 真实扫码登录后的界面：学习通 6 门、知到 1 门、任务点进度、53 节学习通目录、46 个知到视频均来自实时数据。

| 首页（未登录 · 扫码区） | 首页（已登录 · 含快捷跳转 / 双平台课程） |
| --- | --- |
| ![首页未登录](preview/01-home-logged-out.png) | ![首页已登录](preview/02-home-logged-in.png) |

| 我的课程（全部 · 学习通 + 知到） | 学习通课程详情 · 章节目录（真实 53 节） |
| --- | --- |
| ![我的课程](preview/03-courses.png) | ![课程详情](preview/04-course-detail.png) |

| 知到课程详情 · 46 个视频 / 12 章（真实数据） | 刷课助手 · 自动播放脚本 + 模型 API + AI 学习助手 |
| --- | --- |
| ![知到课程详情](preview/13-zhs-detail.png) | ![刷课助手](preview/14-study-helper.png) |

| 联系我 · GitHub + 邮箱 + 快速留言 |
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

## 十二、参考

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

## 十三、许可

本项目采用 [MIT License](LICENSE) 开源。

- Copyright (c) 2026 PKU All in One Contributors（原项目）
- Copyright (c) 2026 Ronglin_Are（HNUST Study Hub 湖科大改版）

本项目是「北京大学 All in One 改」：基于 [PKU-All-in-One](https://github.com/Suiseiseki-2016/PKU-All-in-One)（MIT）改造；湖科大官网 / 教务 / 学习通 / 知到适配、刷课助手与界面为新增或重写，不含北大专属登录凭据或配置。学习通、知到、湖南科技大学等名称与内容版权归各自权利人所有；本项目为非官方个人学习辅助工具，使用前请阅读并遵守各平台规则。
