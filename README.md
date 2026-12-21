# 四种程序谱故障定位方法的复现与比较

本版只对应四篇论文中的实验。各方法均有从程序和测试重新采集覆盖的实现。原论文汇总、作者存档和本地实测值分开保存。使用 Python 标准库、JDK 和普通 CPU。

## 从源码重跑

推荐在独立的 Linux 或 macOS 测试环境解压，进入本目录。需要 CPython 3.10 以上、JDK 21（java 和 javac）、patch、curl、Docker、网络和数 GB 临时空间。测试和编译会执行第三方代码，建议使用无私人文件的临时虚拟机。Docker 需分配至少 3 个 CPU。首次运行用下列命令。

~~~sh
sh full.sh
~~~

可用 PYTHON=/path/to/python3 sh full.sh 指定解释器。脚本下载 Commons Lang 修复提交、Defects4J 反向补丁、触发测试清单和 JUnit 依赖，再下载约 266 MB 的 Codeflaws 归档并校验 SHA-256。C 程序在禁用网络、只读根文件系统的临时容器内运行，镜像用 Debian 12 构建。Java 与 Python 在本机执行。TCAS、QuixBugs 和 Tests4Py 小样本附在 data 中。输出写入 results，重新采集会替换对应快照。raw 用于断点续跑，若要强制重采请在新解压目录运行。网络失败时检查 raw 内的下载文件。sh full.sh lang 或 sh full.sh c 只重建对应的大型数据，再统一运行 run.py。第三方托管地址和不同系统上的 JUnit 行为可能变化。

## 离线复核

~~~sh
python3 run.py
~~~

需要同样的 Python 和 JDK，无需 Docker、MATLAB 或联网。每次重新编译运行 TCAS、执行 Python 的 QuixBugs 及 Tests4Py，另外从本次实测的 Lang 方法谱和 Codeflaws 缩减测试谱重算评分。此路径不重新下载、编译和执行后两套程序，耗时不能作为端到端运行时间。保存原 results 后可用 diff -qr 比较。制图使用 MATLAB R2025b，在根目录执行 addpath('matlab'); draw 或手动启动 GitHub Actions 中的 MATLAB tables and plots。

## 结果与来源

- [Sarhan 与 Beszédes，SCAM 2022](https://doi.org/10.1109/SCAM55253.2022.00038) 表 III–V 给出六项目 297 个版本。依据 [Defects4J Lang](https://github.com/rjust/defects4j/tree/master/framework/projects/Lang) 的 active-bugs.csv 固定 [Commons Lang](https://github.com/apache/commons-lang) 修复提交。lang.py 和 java/Measure.java 双版本运行 JUnit 4.13.2，用 JDK 内置 ASM 记录方法入口。扫描 Test 开头或结尾的测试类，排除初始化错误、修复版不通过以及触发清单之外的异常失败。旧包名 enum 改为 legacyenum，65 号同名局部变量改名，旧版 BigDecimal 比较补显式类型转换。4–8、10 号启用 COMPAT 区域数据。早期 enum 目录仍按原路径枚举测试，类加载失败不计入。61 个版本中 4 个缺少有效触发，详见 data/lang_excluded.csv。57 个版本的逐测试覆盖见 data/lang.json.gz，其中 36 个可映射到唯一故障方法。lang_status.csv 给出筛选，lang.csv 给出逐版本排名，sb_summary.csv 记录论文及本次 Top-k 命中数。版本集合与论文不同。
- [Nica 与 Wotawa，DX 2026](https://doi.org/10.4230/OASIcs.DX.2026.17) 的 [公开材料](https://doi.org/10.5281/zenodo.21431782) 按 CC BY 4.0 保留 TCAS 源码、输入及输出变量，转换 EE1 矩阵作为诊断依据。dx_published.csv 对应表 5、6。tcas.py 与 java/TcasTrace.java 用 Tcas5 作为公共参照，同时记录归档配对结果。kill.csv、dx_tests.csv、dx.csv、dx_summary.csv 和 dx_diagnostic.csv 分别记录失败数、输出与追踪、名次、汇总、Ochiai 的目标覆盖及并列组。切片按 TCAS 控制结构和运行时读写独立实现，不包含 Slicer4J 或 EE2。
- [Kapugama，CCWC 2026](https://doi.org/10.1109/CCWC67433.2026.11393800) 的 [公开结果](https://github.com/charakageethal/ddmin_loc/tree/8e3bdde25c2e1fee672c40aa83f9dc41c01fad71) 提取为 dd_reference.json.gz。[Codeflaws](https://www.comp.nus.edu.sg/~release/codeflaws/) 按可识别的 102 个程序下载，不重新分发 C 源码。codeflaws.py 用 GCC 及 gcov 采集行和分支，41-C-187321 通过 -fsigned-char 确保 char 能表示 EOF。codeflaws.json.gz 逐程序保存标识、差分目标行、初始输入数、异常数、失败输入文件及 DDMIN 各步的通过标识和覆盖。相同输入按程序缓存。多行目标取最早命中，谓词缺失记 EXAM 为 1。[QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) 保留 MIT 许可，delta.py 重跑 4 个程序，循环和条件均记录，递归缓存逐输入清空。delta.csv 按生成数和次序对齐，编辑距离第 4 组在存档中没有匹配。trials.csv 与 c_tests.csv、c_scores.csv 记录两类运行。dd_subject.csv 逐程序配对，dd_summary.csv 分别统计全存档、同名存档及实跑。比较单位为程序，种子数相同不能证明输入相同。
- [Smytzek 与 Zeller，FSE 2026](https://doi.org/10.1145/3808110) 的 [公开材料](https://doi.org/10.5281/zenodo.19494146) 按 CC BY 4.0 提取逐版本均值情形指标 pw_reference.json。依据 run_small_eval.py 选择六个版本，代码和测试取自 [Tests4Py](https://github.com/smythi93/Tests4Py) 所列 smythi93 的 middle、markup、calculator、expression 项目，保留 MIT 许可和各自的 commit 文件。pw.py 在修复版和缺陷版执行同一组测试，记录 pw_tests.csv，逐版本比较见 pw.csv。行覆盖和按测试行加权共 60 行，未复现定义使用链变体或完整 310 个对象。
- O、T、B、SB、G、J、D、N、GP 依次为 Ochiai、Tarantula、Barinel、Sarhan–Beszédes、GenProg、Jaccard、DStar、Naish2、GP13。比较浮点数用绝对误差小于 1e-9。表中原论文数字由各文相应表格或正文录入。排名范围和并列处理按对应论文分别计算。

## 核对本版结果

执行 python3 run.py 后再运行 python3 verify.py 可核对四项实验的数量、失败判定和配对一致数。该检查针对 v3.0 保存的数据，使用新采集数据时若测试环境或公开数据发生变化，请检查 raw/lang 下的 commands.log、data/lang_excluded.csv 和 results 中的逐例文件，保留实际差异。构建和测试阶段曾遇到区域数据遍历超时及 Lang-10 的 Java 堆不足，重跑该版本时将单进程堆上限改为 1 GiB。版本筛选无按用时或排名删减。重跑前建议保留原始压缩包作对照。
