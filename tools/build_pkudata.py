# -*- coding: utf-8 -*-
"""扫描 resources/pku → 生成 static/pkudata.js（本地可读、不含个人信息）。"""
import json, re, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'resources' / 'pku'
OUT = ROOT / 'static' / 'pkudata.js'

def natkey(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', s)]

GROUPS = [
    dict(id='coa', title='计算机组织与体系结构', topic='体系结构', source='local', folders=['计算机组织与体系结构'],
         desc='北大本科生主干基础课《计算机组织与体系结构》课件 13 份：课程概述、计算机基本结构、CISC 与 x86、RISC 与 MIPS、数字电路设计、流水线优化、输入输出接口、中断控制器与定时器、总线标准；附 x86 汇编示例、运算器 / 控制器慕课回顾、MIPS 指令系统（3）。',
         defaultOpen=True),
    dict(id='oss', title='周明辉 · 开源讲解', topic='开源', source='local', folders=['周明辉开源讲解'],
         desc='北大周明辉老师「开源」系列讲义 4 份：开源软件概述与生态研究（51 页）、Git 教程（31 页）、使用 GitHub 进行项目托管（26 页）、开源贡献指南（29 页）。'),
    dict(id='intro', title='北大信科 · 计算机基础资料', topic='计算机基础', source='local', folders=['北京大学信息科学技术学院资料'],
         desc='北大信科计算机基础资料 5 份：《北京大学计算机基础能力手册》561 页、C++ 基础能力手册 158 页、人工智能基础讲义 109 页、计算机理论教室 60 页、IDE + 编程网格 PPT。'),
    dict(id='ics', title='计算机系统导论', topic='系统导论', source='libpku', folders=['libpku/计算机系统导论'],
         desc='《计算机系统导论》（ICS）18 份：2013–2017 期中 / 期末真题、答案、练习（答案版）、2013 页表自映射、2016 期末打印版。'),
    dict(id='introduA', title='计算概论 A', topic='编程入门', source='libpku', folders=['libpku/计算概论A'],
         desc='《计算概论 A》24 份：期末复习 PPT（17 实验班）、2017 期中 6 题参考代码截图、2018 期中 5 题参考代码（txt）、实验班资料 rar。'),
    dict(id='introduB', title='计算概论 B', topic='编程入门', source='libpku', folders=['libpku/计算概论B'],
         desc='《计算概论 B》11 份：杨李林 2018 秋期中小测（HEIC）、雷奕安 2006 / 2007 / 2011 秋期中试卷照片（JPG）。'),
    dict(id='dsa', title='数据结构与算法', topic='数据结构', source='libpku', folders=['libpku/数据结构与算法'],
         desc='《数据结构与算法》47 份：2005–2018 期中 / 期末真题与答案、B 树、模拟卷、复习提纲、王洪庆 / 数算 B 等。'),
    dict(id='algo', title='算法设计与分析', topic='算法', source='libpku', folders=['libpku/算法设计与分析'],
         desc='《算法设计与分析》11 份：2009–2019 期末真题与答案、2017 期中 / 期末回忆（mhtml）、2015 期末图片等。'),
    dict(id='prac', title='程序设计实习', topic='编程实践', source='libpku', folders=['libpku/程序设计实习'],
         desc='《程序设计实习》5 份：2009–2012 历年考题、2015 / 2016 期中、15–17 选择 / 填空答案（rar / zip）。'),
    dict(id='web', title='计算机网络与 Web', topic='网络', source='libpku', folders=['libpku/计算机网络与Web'],
         desc='《计算机网络与 Web》5 份：2012 秋资料汇总、往年题、2012 考题回忆、期末复习笔记（高飙）。'),
    dict(id='other', title='其他 CS 课程（AI · 数据库 · 信息论 · Java）', topic='AI / 数据', source='libpku', multiCourse=True,
         folders=['libpku/人工智能', 'libpku/人工智能概论', 'libpku/数据库概论', 'libpku/数据仓库与数据挖掘', 'libpku/信息论与编码基础', 'libpku/JAVA', 'libpku/数算实习'],
         desc='其他 CS 课程 12 份：人工智能（林作铨 2013 春期末）、人工智能概论知识点整理、数据库概论 2019、数据仓库与数据挖掘 4 份、信息论与编码基础 2016–2018、JAVA 2018 春期末、数算实习 2018 考试模板。'),
]

groups_out = []
for g in GROUPS:
    files = []
    sections = []
    for folder in g['folders']:
        root = RES / folder
        if not root.is_dir():
            print('WARN missing', folder)
            continue
        if g.get('multiCourse'):
            sec = root.name
            for p in root.rglob('*'):
                if p.is_file():
                    files.append((sec, p))
        else:
            for p in root.rglob('*'):
                if p.is_file():
                    sub = str(p.parent.relative_to(root)).replace('\\', '/')
                    sec = '' if g['source'] == 'local' else (sub if sub and sub != '.' else '综合资料')
                    files.append((sec, p))
    # natural sort by section then name
    sec_order = []
    for sec, _ in files:
        if sec not in sec_order:
            sec_order.append(sec)
    if g.get('multiCourse'):
        sec_order = [f.split('/')[-1] for f in g['folders']]
    else:
        rest = [s for s in sec_order if s != '综合资料']
        rest.sort(key=natkey)
        sec_order = (['综合资料'] if '综合资料' in sec_order else []) + rest
    flist = []
    for sec in sec_order:
        part = sorted([p for s, p in files if s == sec], key=lambda p: natkey(p.name))
        for p in part:
            rel = str(p.relative_to(RES)).replace('\\', '/')
            suffix = p.suffix.lower().lstrip('.')
            name = p.name[:-len(p.suffix)] if p.suffix else p.name
            flist.append(dict(name=name, ext=suffix or 'file', section=sec, size=p.stat().st_size,
                              url='/resources/pku/' + urllib.parse.quote(rel, safe='/')))
    groups_out.append(dict(id=g['id'], title=g['title'], topic=g['topic'], source=g['source'],
                           sourceLabel='你给的资料' if g['source'] == 'local' else 'lib-pku/libpku',
                           desc=g['desc'], defaultOpen=bool(g.get('defaultOpen')), files=flist))
    print(g['id'], len(flist), 'files', round(sum(f['size'] for f in flist) / 1024 / 1024, 1), 'MB')

meta = dict(
    updated='2026-12-25',
    repo='https://github.com/lib-pku/libpku',
    site='https://lib-pku.github.io/',
    repoNote='你 GitHub Star 的 lib-pku/libpku（「贵校课程资料民间整理」，约 697 MB / 960 个文件，2022-01 最后更新）。这里精选了 CS 相关 14 门课；高数 / 线代 / 通选等没搬，可去原仓库或资料站找。',
    localNote='资料保存在本机 resources/pku/（未进公开仓库，版权归原作者 / 贡献者，仅供个人学习，请勿二次分发）。换电脑 / 分享仓库时这些文件不随仓库走。',
)
js = '/* 北大资料目录（由本地 resources/pku/ 扫描生成；2026-12-25） */\n' + \
     "'use strict';\n\n" + \
     'const PKU_META = ' + json.dumps(meta, ensure_ascii=False, indent=2) + ';\n\n' + \
     'const PKU_GROUPS = ' + json.dumps(groups_out, ensure_ascii=False, indent=2) + ';\n'
OUT.write_text(js, encoding='utf-8')
print('wrote', OUT, round(OUT.stat().st_size / 1024, 1), 'KB; groups', len(groups_out), 'files', sum(len(g['files']) for g in groups_out))
