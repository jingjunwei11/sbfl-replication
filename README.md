# 四种基于程序谱的故障定位方法

## 运行手册

在解压后的目录运行以下命令。只需 CPython 3.9 或更高版本的标准库，不需要网络、GPU、Docker、Java 或 MATLAB。

~~~sh
python3 run.py
~~~

Windows 可使用 py -3 run.py。程序会覆盖 results 下的同名 CSV。保留 data 目录即可重复运行。已用 CPython 3.9.6 和 3.14 测试，统计量的末位浮点数可能不同。核对输出应为 DX 132/132，FSE 450/450，DDMIN 的四项分别为 90、90、90、87。FSE 的 450 项是从作者逐版本结果重算的汇总值，不是 310 个项目重新采集事件。不要使用 -O 关闭核验断言。

## 实验范围

- sarhan.py 从 26 个方法的覆盖计数重算 Chart-6，再对 Defects4J 六个项目的 321 个版本按行定位，对 BugsInPy 179 个版本按方法定位。results/chart.csv、defects.csv、methods.csv 和 rank_summary.csv 保存排名。按故障目标中的最佳分数取并列中位名次。原论文 297 个方法级版本与当前样本不同。
- slice.py 从 EE1、EE2 的 0/1 普通覆盖、切片覆盖和通过标识重算 132 组排名与检查代价。覆盖来自作者 JSR，未重新运行切片器。slice.csv 比较 Java 排名、精确浮点相等与未作零截断的公式。dx_check.csv 按论文表 5、6、8、9 核对，行号按矩阵的 Java 文件头加两行。检查时对每个类只取其对应测试。
- delta.py 直接运行 data/quix 下的程序、参考实现和测试。对每个失败输入执行子集与补集最小化，用 sys.settrace 获取行覆盖，用 AST 记录条件与循环，递归缓存按输入清空。trials.csv 记录每个中间输入，delta.csv 是五种评分与参考记录的对照。Levenshtein 第四个失败种子新增 60 个输入，参考数据无匹配，按生成数和次序配对其余五组。if_only.csv 不记录循环条件。delta_summary.csv 的 new、extended、subset、archive 分别为 18 组配对重跑、19 组全重跑、作者四程序记录和作者 106 程序记录。各程序先取均值再取中位数。Codeflaws 只参与归档核算。
- proximity.py 在 middle 实测和 thefuck 第 17 号缺陷的事件上运行 PWFL-L。用每行最后一次出现的测试块位置除以块数，在覆盖它的失败测试间取均值。proximity.csv 为结果。pairs.csv 是扩展实验，用 179 个版本的调用记录，按测试编号排序，将第 i 个失败调用集合前接第 (i+shift) mod P 个通过集合模拟双行测试，保留原通过测试。它不还原真实断言顺序。archive.csv 对 310 份逐版本记录取均值，pw_check.csv 比对原论文表 1 的未加权组和表 2，bootstrap.csv 对 L 与基线按版本配对抽样。
- shared.py 在最长公共子串长度程序上固定八组输入，重跑四种方法。backward.csv 保留每次执行的覆盖与动态切片。依据当前程序的语句语义追踪循环、条件、字典最近写入和返回值依赖，未实现通用 Python 切片器。shared.csv 逐组报告第 9 行的平均并列名次。paired 和 weighted 使用相同双块覆盖，一项通过输入置于一项失败输入前，按组内生成次序循环配对。
- O、T、SB、G、J、D、N、GP 对应 Ochiai、Tarantula、Sarhan–Beszédes、GenProg、Jaccard、DStar、Naish2、GP13。排名从 1 开始。没有通过测试时 DDMIN 的 T 按作者程序取正无穷。

## 数据与出处

data 中的压缩文件为 gzip JSON。matrix 是逐测试二值矩阵。defects 为每个版本的失败数、通过数、目标计数和覆盖计数频数。graphs 是每个方法的通过及失败测试 ID、补丁标识。events 为测试结果、分块覆盖和补丁目标。带 reference 或 published 的文件仅用于归档统计或事后核对。

- [Sarhan 与 Beszédes，SCAM 2022](https://doi.org/10.1109/SCAM55253.2022.00038) 表 I 提供 26 个方法计数。[华盛顿大学 GZoltar 数据](https://fault-localization.cs.washington.edu/) 和 [XAI4FL 标注](https://github.com/soarsmu/XAI4FL/tree/ca7bd5d69a1f6e4693d1d138d4bd70185303c0c1/Buggy_Line) 用于构造行级扩展。data/sources.csv 记录 395 个输入的哈希和筛选原因。
- [Nica 与 Wotawa，DX 2026](https://doi.org/10.4230/OASIcs.DX.2026.17) 的 [Zenodo 数据](https://doi.org/10.5281/zenodo.21431782) 按 CC BY 4.0 提取 TCAS 矩阵。[JSR](https://github.com/SchleichJonas/JSR) 提供并列规则。
- [Kapugama，CCWC 2026](https://doi.org/10.1109/CCWC67433.2026.11393800) 的 [DDMIN-LOC](https://github.com/charakageethal/ddmin_loc/tree/8e3bdde25c2e1fee672c40aa83f9dc41c01fad71) 提供参考结果。[QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) 四组代码和测试保留 MIT 授权。
- [Smytzek 与 Zeller，FSE 2026](https://doi.org/10.1145/3808110) 的 [Zenodo 材料](https://doi.org/10.5281/zenodo.19494146) 按 CC BY 4.0 提取事件、调用覆盖和逐版本指标。middle.py 和 tests.py 保留上游 Apache 2.0 许可，见 data/LICENSE-PWFL。补丁行取自 [BugsInPy](https://github.com/soarsmu/BugsInPy/tree/11c5f1eea954a42132cfd06bf257766a7963e0fd)。仅保留在调用行映射中命中非空、非注释删除行且有失败调用和通过样本的版本。

## 可选操作

若需复核数据转换，将上述材料依次命名为 xa.zip、tcas.zip（EE1_EE2_matrices.zip）、dd.zip、quix.zip、pwfl.zip、bugs.zip。放入同一目录 DIR，GitHub 项目使用 ZIP 源码。将华盛顿大学 data/项目/编号/gzoltar-files.tar.gz 保存为 DIR/gz/项目-编号.tgz。可用 python3 prepare.py DIR 和 python3 defects.py DIR 重建压缩输入。原论文数值单独保存在dx_published.csv 和 pw_published.csv 中，顺序与论文相同。

图表在 MATLAB R2025b 中于根目录运行 addpath('matlab'); draw ，也可以手动启动 GitHub Actions 的 MATLAB tables and plots 工作流。绘图与计分相互独立。

## v2.0 配对对照与统计分析

运行入口仍为 python3 run.py。所有新增实验由 controls.py 执行。版本 1.0 保留原来的逐项核对结果。新增的对照均属于扩展实验，不能当作作者原论文报告的数值。

1. Java 失败测试删减。defects.py 在导入时额外保存 failed_masks.json.gz，按覆盖同一组失败测试的代码行和通过次数压缩。每个版本的第 j 个失败测试对应整数的第 j 个低位。121 个多失败版本分别穷举只保留一项、只去掉一项的选择。failure_removal.csv 中 covered 为 0 时没有目标行被剩余失败测试执行，名次编码为候选数加一。计算名次变化频数时单列这些情况。java_projects.csv 给出项目差值、归一化差值与逐项目剔除后的版本均值。
2. TCAS 析因实验。factorial.csv 按变体、布局和公式保存原始 80 行、共同 65 行的基线、仅替换失败覆盖、仅替换通过覆盖、全部替换五种结果。后三种与共同基线使用相同列。interaction 等于双替换减去两个单替换结果再加共同基线。factorial_summary.csv 对 11 个变体取均值。
3. DDMIN 输入对照。deletions.csv 的 rep=0 是原始最小化，1 至 30 为保持输入数和各长度频数的随机删除。对每个长度的不同子序列按字典序编号后均匀无放回抽样。分隔符也允许删除。w0 至 w100 为五种谓词权重下的平均并列名次，缺失谓词赋零。w100 与作者的谓词专用 EXAM 评价口径不同。by_seed.csv 和 generator.csv 分别按种子、程序聚合。mutants.csv 在参考实现的字符比较上翻转等号，重放相同输入。未触发失败的变体不计算名次。
4. PWFL 方向对照。在 179 个版本的失败调用前，随机有放回抽取 1、3、7 个通过测试块，每个版本和长度重复 30 次。随机流按版本、失败测试和重复编号固定，短前缀包含于长前缀。pw_repeats.csv 的三列名次分别为不加权、越晚权重越高、反向计算距离。每组三个处理的覆盖并集相同。pw_versions.csv 按版本汇总，pw_dose.csv 按长度汇总，pw_projects.csv 用一个前置块做项目级比较。
5. tests.csv 给出两个双侧符号翻转检验。先在每个版本内计算相对基线的名次差除以候选数，再在项目内取均值，以项目为单位枚举所有正负号组合。报告项目等权平均差（百分点）与 Holm 校正值。其解释依赖项目差值在零假设下可独立翻转的假设。重复运行与同项目版本不作独立样本。随机流以 2026 和各层编号组成的字符串初始化。

还可用 python3 check_controls.py 运行独立校验。MATLAB 生成的扩展图表位于 rendered。图表以对应的 CSV 为输入，先运行计分程序即可重新绘制。
