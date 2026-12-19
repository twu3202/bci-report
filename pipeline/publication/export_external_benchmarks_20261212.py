"""Export the reviewed cohort-level rows for the December 12 benchmark release."""

import argparse
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from .cohort_guard import assert_valid_cohorts
    from .export_snapshot import validate_public
else:
    from cohort_guard import assert_valid_cohorts
    from export_snapshot import validate_public


ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "research/publication_review_20261212"
RELEASE = "external-benchmarks-20261212"
FILENAME = RELEASE + ".json"
OUTPUTS = [ROOT / "site" / folder / "data" / FILENAME for folder in ("src", "public")]
TRANSLATIONS = ROOT / "site/src/data/external-benchmarks-zh-20261212.json"


def text(en, zh):
    return {"en": en, "zh": zh}


def row(label, n, unit, estimate, ci=None):
    scale, lower, upper = {"%": (100, 0, 100), "pp": (100, -100, 100),
                           "AUROC": (1, 0, 1), "delta AUROC": (1, -1, 1),
                           "tail fraction": (1, 0, 1)}[unit]
    values = [float(x) * scale for x in (estimate, *(ci or ()))]
    if ((ci is not None and (len(ci) != 2 or ci[0] > ci[1]))
            or not all(math.isfinite(x) and lower <= x <= upper for x in values)):
        raise ValueError(f"Invalid interval or unit for {label['en']}")
    return {"label": label, "n_participants": n, "unit": unit, "estimate": values[0],
            "interval_95": values[1:] if ci is not None else None}


def cog_study(data):
    n = data["held_out_nominal_units"]
    targets = data["targets"]
    same, other = (targets[k] for k in ("later_visit_same_person", "later_visit_new_person"))
    if (n != 17 or data["status"] != "all_frozen_controls_complete"
            or data["controls_support"]["matching_target_windows"] != 7344
            or data["real_edge_comparison"]["argmax_disagreements"]):
        raise ValueError("COG-BCI run is incomplete or outside the reviewed scope")
    rows = []
    for scope, label in ((same, text("Same person", "本人训练")), (other, text("Other 16 people", "其余 16 人训练"))):
        for name, en, zh in (("eeg", "EEG", "EEG"), ("ecg", "ECG only", "仅 ECG"), ("schedule", "schedule only", "仅时间表")):
            score = scope["models"][name]
            rows.append(row(text(label["en"] + " · " + en, label["zh"] + " · " + zh), n, "%",
                            score["balanced_accuracy"], score["balanced_accuracy_interval"]))
        for name, en, zh in (("eeg_minus_ecg", "EEG minus ECG", "EEG 减 ECG"),
                             ("eeg_minus_schedule", "EEG minus schedule", "EEG 减时间表")):
            delta = scope["paired_balanced_accuracy"][name]
            rows.append(row(text(label["en"] + " · " + en, label["zh"] + " · " + zh), n, "pp",
                            delta["estimate"], delta["interval"]))
    comparisons = (
        (text("Same person minus pooled other people", "本人减其余人合并训练"), data["same_minus_pooled_other_eeg"]),
        (text("Same person minus average single donor, equal training volume", "相同训练量下，本人减其余单人模型的均值"),
         data["matched_training_size_sensitivity"]["same_minus_mean_other_single_donor_eeg"]),
    )
    for label, delta in comparisons:
        rows.append(row(label, n, "pp", delta["estimate"], delta["interval"]))
    donor = data["matched_training_size_sensitivity"]["other_donor_mean_ba"]
    rows.append(row(text("Average single donor · EEG", "逐一用其他单人训练 · EEG 均值"),
                    n, "%", donor["estimate"], donor["interval"]))
    null = {}
    for scope, en, zh in (("later_visit_same_person", "Same person", "本人训练"),
                          ("later_visit_new_person", "Other 16 people", "其余 16 人训练")):
        result = targets[scope]
        test = result["training_label_permutation"]
        draws = test["balanced_accuracy_by_draw"]
        if len(draws) != test["draws"] or len(draws) != 32:
            raise ValueError("COG-BCI requires all file-level permutations")
        null[scope] = {"draws": len(draws), "at_or_above_observed": test["at_or_above_observed"],
                       "plus_one_tail_fraction": test["plus_one_tail_fraction"]}
        rows.append(row(text(en + " · file-label permutation median", zh + " · 文件标签置换准确率中位数"),
                        n, "%", test["median"]))
        rows.append(row(text(en + " · permutation tail fraction (plus one)", zh + " · 置换加一尾部比例"),
                        n, "tail fraction", test["plus_one_tail_fraction"]))
    return {
        "id": "cog-bci-third-visit", "n_participants": n, "n_test_windows": 7344, "chance_pct": 100 / 3,
        "title": text("COG-BCI · predicting the assigned N-back condition at the third visit", "COG-BCI · 在第三次访视预测 N-back 任务条件"),
        "design": text("For 17 nominal participants, compare EEG, ECG and a schedule-only model on the same 7,344 one-second windows. All three predict the assigned 0-, 1- or 2-back condition. Training uses either the target’s first two visits (864 windows) or the other 16 people’s first two visits (13,824 windows).",
                       "17 个名义被试共 7,344 个一秒测试窗。三个模型分别读取 EEG、ECG 或时间表，预测实验指定的 0、1、2-back 条件。训练使用被试本人的前两次访视（864 窗），或其余 16 人的前两次访视（13,824 窗）。"),
        "rows": rows, "training_label_controls": null, "bootstrap": data["bootstrap"],
        "training_windows_per_fold": data["training_windows_per_fold"],
        "reading": text("Both EEG training comparisons have paired intervals spanning zero, including the equal-volume comparison with individual donors. The 32 control draws shuffle condition labels across training files within each person and visit. Each condition occupies its own recording. S1 through S3 are the visit labels in the release. The calendar intervals are unknown.",
                        "两种 EEG 训练比较的配对区间均跨零，包括逐一使用单名供体训练的等量对照。32 次置换在同一人、同一访视的训练文件之间打乱条件标签。各条件来自不同记录。S1 至 S3 沿用发布文件的访视编号，实际日历间隔尚未核实。"),
        "source_version": "4",
        "references": [{"label": text("Hinss et al. · COG-BCI archive (CC BY 4.0)", "Hinss 等 · COG-BCI 数据归档（CC BY 4.0）"), "url": "https://doi.org/10.5281/zenodo.7413650"}],
    }


def minirocket_study(data):
    n = data["n_subjects"]
    if (data["scale"], data["metric"], n, data["n_windows"], data["n_folds"]) != (
            "fraction", "subject_mean_balanced_accuracy", 36, 2160, 5):
        raise ValueError("MiniRocket input differs from the reviewed split")
    rows = []
    for key, label in (("minirocket", "MiniRocket"), ("logpower", "Log band power")):
        score = data["methods"][key]
        zh = "频带对数功率" if key == "logpower" else label
        rows.append(row(text(label + " + ridge", zh + " + ridge"), n, "%", score["score"], score["ci95"]))
        rows.append(row(text(label + " · training-label control", zh + " · 训练标签交换对照"), n, "%",
                        score["control_score"], score["control_ci95"]))
    delta = data["paired_difference"]
    if delta["direction"] != "minirocket minus logpower":
        raise ValueError("MiniRocket contrast direction changed")
    rows.append(row(text("MiniRocket minus log band power", "MiniRocket 减频带对数功率"), n, "pp", delta["score"], delta["ci95"]))
    return {
        "id": "eegmat-minirocket", "n_participants": n, "n_test_windows": data["n_windows"], "chance_pct": 50,
        "title": text("EEGMAT · can random convolution features improve the readout?", "EEGMAT · 随机卷积特征能改善分类吗？"),
        "design": text("The same 36 participants contribute two recordings each, one before the task and one during arithmetic. Both models use the same two-second windows, 19 electrodes and ridge classifier. Five folds hold out entire people. MiniRocket has 1,008 features and uses no pretrained weights. The comparator uses 95 channel-by-band log powers.",
                       "36 名被试各贡献一份任务前记录和一份心算记录。两个模型使用相同的两秒窗、19 个电极和 ridge 分类器，五折均按整人留出。MiniRocket 提取 1,008 个特征，无需预训练权重。频谱基线使用 95 个通道与频带组合的对数功率。"),
        "rows": rows, "fit_counts": data["fit_counts"], "bootstrap_replicates": data["bootstrap_replicates"],
        "reading": text("MiniRocket scored below the spectral baseline. The paired interval also allows a small MiniRocket gain. The control swaps the two recording labels for approximately half the training subjects while retaining the true test labels. Results average 16 control fits per fold. The intervals condition on this cohort, feature seed and fitted folds. Differences between the task and rest recordings can also contribute to decoding.",
                        "MiniRocket 的均值低于频谱基线，配对区间也容许 MiniRocket 有小幅优势。负对照交换约一半训练被试的两份记录标签，测试标签保持原样，每折汇总 16 次对照。区间以该队列、特征种子及已拟合的各折为条件。任务与静息文件的记录差异也可能贡献解码信息。"),
        "references": [
            {"label": text("Zyma et al. · PhysioNet EEGMAT 1.0.0 (ODC-By)", "Zyma 等 · PhysioNet EEGMAT 1.0.0（ODC-By）"), "url": "https://physionet.org/content/eegmat/1.0.0/"},
            {"label": text("Dempster et al. · MiniRocket implementation", "Dempster 等 · MiniRocket 实现"), "url": "https://github.com/angus924/minirocket/tree/0b1c245d9c9dbc50886f28bc7b32d5d45b5663d6"},
        ],
    }


def kalunga_study(data):
    n = data["participants"]
    if n != 12 or data["record_doi"] != "10.5281/zenodo.2392979":
        raise ValueError("Unexpected Kalunga cohort or source")
    fields = [
        ("one_harmonic_active_ba", "Single-harmonic CCA · active trials", "单谐波 CCA · 刺激试次", "%"),
        ("two_harmonic_active_ba", "Two-harmonic CCA · active trials", "双谐波 CCA · 刺激试次", "%"),
        ("two_minus_one_active_ba", "Two minus one harmonic · active trials", "双谐波减单谐波 · 刺激试次", "pp"),
        ("logreg_four_class_ba", "Four-class logistic readout · balanced accuracy", "四分类逻辑回归 · 平衡准确率", "%"),
        ("threshold_four_class_ba", "Peak-score threshold · four-class balanced accuracy", "峰值阈值 · 四类平衡准确率", "%"),
        ("logreg_minus_threshold_four_class_ba", "Logistic readout minus threshold · four-class balanced accuracy", "逻辑回归减峰值阈值 · 四类平衡准确率", "pp"),
        ("logreg_fixation_false_command", "Logistic readout · false command on fixation", "逻辑回归 · 注视固定点时的误触发率", "%"),
        ("threshold_fixation_false_command", "Peak-score threshold · false command on fixation", "峰值阈值 · 注视固定点时的误触发率", "%"),
        ("logreg_active_correct_frequency", "Logistic readout · correct frequency on active trials", "逻辑回归 · 刺激试次正确指令率", "%"),
        ("threshold_active_correct_frequency", "Peak-score threshold · correct frequency on active trials", "峰值阈值 · 刺激试次正确指令率", "%"),
        ("logreg_active_any_command", "Logistic readout · any command on active trials", "逻辑回归 · 刺激试次发出任意指令的比例", "%"),
        ("threshold_active_any_command", "Peak-score threshold · any command on active trials", "峰值阈值 · 刺激试次发出任意指令的比例", "%"),
        ("schedule_active_ba", "Trial position alone · active balanced accuracy", "仅用试次位置 · 刺激试次平衡准确率", "%"),
        ("schedule_four_class_ba", "Trial position alone · four-class balanced accuracy", "仅用试次位置 · 四类平衡准确率", "%"),
    ]
    rows = []
    for key, en, zh, unit in fields:
        m = data["metrics"][key]
        rows.append(row(text(en, zh), n, unit, m["mean"], m["ci95"]))
    for key, en, zh in (("active", "Active trials", "刺激试次"), ("four", "Four classes", "四分类")):
        perm = data["permutation"][key]
        rows.append(row(text(en + " · shuffled-label mean", zh + " · 标签置换均值"), n, "%", perm["mean"]))
        rows.append(row(text(en + " · shuffled-label 95th percentile", zh + " · 标签置换第 95 百分位数"),
                        n, "%", perm["p95"]))
        rows.append(row(text(en + " · permutation tail fraction (plus one)", zh + " · 置换加一尾部比例"),
                        n, "tail fraction", perm["p_ge_observed"]))
    return {
        "id": "kalunga-frequency-and-fixation", "n_participants": n, "n_test_windows": data["trials"],
        "class_counts": data["class_counts"], "chance_pct": {"active": 100 / 3, "four_class": 25},
        "retained_runs": data["runs"], "permutation_controls": data["permutation"], "decision_gates": data["gates"],
        "cross_identity_md5_groups": data["cohort"]["cross_identity_md5_groups"],
        "title": text("Kalunga2016 · recognizing a flicker frequency and rejecting fixation", "Kalunga2016 · 识别注视频率与固定点试次"),
        "design": text("Eight posterior EEG channels cover instructed fixation and three flicker frequencies (13, 17 and 21 Hz). Fixed-reference canonical correlation analysis (CCA) uses a two-second window on active trials. For the four-class task, the classifier and the separate fixation threshold use only the other participants’ recordings for calibration.",
                       "八个后部 EEG 电极记录注视固定点和三个闪烁频率（13、17 和 21 Hz）的试次。固定参考的典型相关分析（CCA）从两秒窗识别刺激频率。四分类任务中的逻辑回归和单独的注视阈值均只用其余被试的记录校准。"),
        "rows": rows,
        "reading": text("The trial-position control outscored both EEG decoders. The 199 within-run shuffles disrupt the recurring schedule. The active frequencies follow the same sequence across retained runs. Fixation placement varies between two schedules. A trial-position model learns this structure without reading EEG. Neither EEG operating point met both prespecified criteria of at most 10% false commands on fixation and at least 70% correct commands on active trials. Continuous idle time and physical device control were not measured.",
                        "试次位置对照得分高于两种 EEG 四分类模型。199 次运行内标签置换同时打乱了反复出现的顺序。保留记录中，刺激频率的先后顺序相同，注视固定点的试次有两种安排。位置对照只用其他被试的标签序列即可利用这种结构。两种 EEG 方案均未同时达到注视时误触发率不超过 10%、刺激时正确指令率至少 70% 的预设标准。实验没有测量连续空闲时间或实际设备控制。"),
        "references": [
            {"label": text("Chevallier and Kalunga · original recordings (CC BY 4.0)", "Chevallier 与 Kalunga · 原始记录（CC BY 4.0）"), "url": "https://doi.org/10.5281/zenodo.2392979"},
            {"label": text("MOABB · corrected event codes", "MOABB · 修正后的事件编码"), "url": "https://moabb.neurotechx.com/docs/generated/moabb.datasets.Kalunga2016.html"},
        ],
    }


def intake_checks(scanlon, wang):
    if not (scanlon["participants"] == wang["participants"] == 2
            and scanlon["mne_matching_windows"] == scanlon["windows"]
            and wang["all_sizes_and_sha256_match_pinned_author_and_archive"]):
        raise ValueError("Waveform intake checks failed")
    windows = scanlon["windows"]
    adjacent = scanlon["windows_with_adjacent_tone"]
    pairs = scanlon["overlapping_opposite_label_pairs"]
    files = wang["full_original_mat_objects"]
    n_train = wang["independent_calibration_training_trials_per_person_per_arm"]
    n_test = wang["shared_day_2_feedback_target_trials_per_person"]
    return [
        {"name": "Scanlon · ds004033", "n_participants": 2, "url": scanlon["source_url"],
         "windows": windows, "windows_with_another_tone": adjacent, "overlapping_opposite_label_pairs": pairs,
         "finding": text(
             f"Two readers agreed on all {windows} EEG windows. Another tone fell inside {adjacent} windows, and {pairs} pairs with opposite labels shared raw samples. The channels also had large offsets before baseline correction. A decoding split needs disjoint raw samples and timing controls.",
             f"两个读取程序在全部 {windows} 个 EEG 窗上得到相同数值。其中 {adjacent} 个窗还含相邻音调，{pairs} 对不同标签的窗共享原始采样点。基线校正前存在明显通道偏置，后续解码需按原始采样范围隔离训练和测试，并加入刺激时序对照。")},
        {"name": "Wang MI4", "n_participants": 2, "url": "https://doi.org/10.1109/TNSRE.2025.3591254",
         "verified_mat_files": files, "calibration_trials_per_person": n_train, "feedback_trials_per_person": n_test,
         "finding": text(
             f"All {files} original MAT files matched the author and archive checksums. The offline pipeline trained on {n_train} calibration trials per person and tested on the same {n_test} day-two feedback trials for both training days. A continuous cursor clock or trajectory has yet to be verified.",
             f"{files} 份原始 MAT 均通过作者与归档摘要核对。离线流程每名被试用 {n_train} 个校准试次训练，两种训练日方案在同一批第 2 天的 {n_test} 个历史反馈试次上测试。连续光标时钟与轨迹仍待核验。")},
    ]


def pursue_intake(data):
    windows = data["stimulus_windows"]
    responses = data["windows_with_response_0_800ms"]
    total = windows["total"]
    overlap = responses["total"]
    if (data["source_doi"] != "10.18112/openneuro.ds007056.v1.1.1" or data["subjects_completed"] != 2
            or data["channels_per_recording"] != 32 or data["sampling_rate_hz"] != 500
            or data["epoch_ms"] != [-200, 800] or data["event_code_mismatches"] != 0
            or not data["set_latency_equals_tsv_sample_plus_one_all"] or data["physical_units_verified"]
            or not data["independent_mat_v5_samples_equal_to_scipy"] or not data["mne_samples_equal_after_reader_scaling"]
            or not data["mne_annotations_match_sidecars"] or data["embedded_data_dtype"] != "float32"
            or windows["rare_target"] + windows["frequent_nontarget"] != total
            or responses["rare_target"] + responses["frequent_nontarget"] != overlap or not 0 <= overlap <= total):
        raise ValueError("PURSUE waveform check differs from the reviewed scope")
    size = data["verified_set_bytes"]
    return {
        "name": "PURSUE P300 · ds007056", "n_participants": 2, "url": "https://doi.org/" + data["source_doi"],
        "verified_set_bytes": size, "event_rows": data["event_rows"], "event_code_mismatches": 0,
        "stimulus_windows": {k: windows[k] for k in ("rare_target", "frequent_nontarget", "total")},
        "windows_with_response_0_800ms": {k: responses[k] for k in ("rare_target", "frequent_nontarget", "total")},
        "epoch_ms": data["epoch_ms"], "sampling_rate_hz": data["sampling_rate_hz"],
        "physical_units_verified": False, "total_sample_frames": data["total_sample_frames"],
        "embedded_data_dtype": data["embedded_data_dtype"], "channels_per_recording": data["channels_per_recording"],
        "independent_mat_v5_samples_equal_to_scipy": True, "mne_samples_equal_after_reader_scaling": True,
        "mne_annotations_match_sidecars": True,
        "finding": text(f"Two verified SET files ({size:,} bytes) contained 32 channels at 500 Hz. A byte-level MAT reader agreed with SciPy on every stored sample. MNE reproduced the values after its unit conversion, and embedded event codes and positions matched the event tables. Of {total:,} stimulus windows from −200 to 800 ms, {overlap:,} contained a response marker in the first 800 ms after onset. A future target decoder will need to account for response activity. The files do not establish the physical amplitude units.",
                        f"两份核验过的 SET 文件共 {size:,} 字节，均为 32 通道、500 Hz。独立 MAT 字节读取器与 SciPy 逐采样值一致，MNE 的读数也符合其缩放约定。内嵌事件码与位置和事件表一致。在刺激前 200 毫秒至刺激后 800 毫秒的 {total:,} 个窗中，{overlap:,} 个在刺激后前 800 毫秒内含反应标记。后续解码需要控制与反应相关的活动。文件未给出可核实的物理幅值单位。"),
    }


def braincodes_study(data, exo):
    n = data["participants"]
    if (n != exo["participants"] or data["trials"] != exo["trials"] or data["class_counts"] != exo["class_counts"]
            or not data["analytic_predictions_reproduced"] or data["n_features"] != 128):
        raise ValueError("BrainCodes and the analytic comparator must share verified test windows")
    rows = []
    metrics = data["metrics_fraction"]
    for key, en, zh in (("pretrained", "Pretrained BrainCodes", "预训练 BrainCodes"),
                        ("random_backbone", "Random backbone with the same pretrained codec", "同一预训练 codec + 随机骨干"),
                        ("harmonic", "Harmonic CCA + logistic readout", "谐波 CCA + 逻辑回归"),
                        ("ordinal_only", "Trial position only", "仅用试次位置")):
        m = metrics[key]["balanced_accuracy"]
        rows.append(row(text(en, zh), n, "%", m["mean"], m["ci95"]))
    for key, en, zh in (("pretrained_minus_random_backbone", "Pretrained minus random backbone", "预训练骨干减随机骨干"),
                        ("pretrained_minus_harmonic", "Pretrained minus harmonic model", "预训练模型减谐波模型")):
        diff = data["paired_differences_fraction"][key]
        rows.append(row(text(en, zh), n, "pp", diff["mean"], diff["ci95"]))
    for arm, en, zh in (("pretrained", "Pretrained", "预训练模型"), ("random_backbone", "Random backbone", "随机骨干"),
                        ("harmonic", "Harmonic model", "谐波模型"), ("ordinal_only", "Trial position", "试次位置")):
        for key, label_en, label_zh in (("fixation_false_command", "false command on fixation", "注视固定点时的误触发率"),
                                        ("active_correct_frequency", "correct frequency on active trials", "刺激试次正确指令率")):
            m = metrics[arm][key]
            rows.append(row(text(en + " · " + label_en, zh + " · " + label_zh), n, "%", m["mean"], m["ci95"]))
    null = data["permutation_null"]
    if null["count"] != 199:
        raise ValueError("Incomplete BrainCodes permutation control")
    rows.extend([
        row(text("Pretrained · shuffled-label mean", "预训练模型 · 标签置换均值"), n, "%", null["mean"]),
        row(text("Pretrained · shuffled-label 95th percentile", "预训练模型 · 标签置换第 95 百分位数"), n, "%", null["p95"]),
        row(text("Pretrained · permutation tail fraction (plus one)", "预训练模型 · 置换加一尾部比例"),
            n, "tail fraction", null["p_ge_observed"]),
    ])
    return {
        "id": "kalunga-braincodes", "n_participants": n, "n_test_windows": data["trials"], "chance_pct": 25,
        "title": text("BrainCodes · frozen EEG features on the same Kalunga trials", "BrainCodes · 在同一批 Kalunga 试次检验冻结特征"),
        "design": text("The released BioCodec tokenizer and BrainCodes encoder process the same two-second windows as the harmonic model. Each window gives a 128-dimensional mean embedding at 250 Hz. A balanced logistic head is trained on the other 11 people. A second arm uses the identical pretrained codec and a randomly initialized backbone.",
                       "发布的 BioCodec 分词器和 BrainCodes 编码器读取与谐波模型相同的两秒窗。输入重采样到 250 Hz，每窗提取 128 维平均表示。逻辑回归分类头只用其余 11 人训练。随机骨干对照沿用同一个预训练 codec。"),
        "rows": rows,
        "reading": text("The paired interval comparing pretrained and random backbones spans zero. Both mean scores trail the harmonic model and the trial-position control. This eight-channel montage is outside the backbone’s reported 16–64 channel pretraining range. Results use mean pooling, one random backbone seed and the recorded stimulus schedules. The 199 within-run label shuffles break the link to stimulus order as well as to EEG. Recording-level overlap with pretraining has not been independently ruled out.",
                        "预训练与随机骨干差值的配对区间跨零，两者均值均低于谐波模型与试次位置对照。八通道配置超出骨干预训练所报告的 16 至 64 通道范围。比较限定于平均池化、一个随机骨干种子和这套固定刺激顺序。199 次运行内标签置换同时打破了标签与刺激顺序、脑电之间的关联。预训练与评测记录是否重叠尚缺独立核查。"),
        "references": [
            {"label": text("Microsoft · BrainCodes", "微软 · BrainCodes"), "url": "https://github.com/microsoft/BrainCodes/tree/b075ec094633f0cc5293681030d1e00dc1cb9e18"},
            {"label": text("BioCodec · tokenizer", "BioCodec 分词器"), "url": "https://github.com/klean2050/BioCodec-release/tree/575bf6ea7ae14a34754b217d9b940597a16951bd"},
            {"label": text("Original Kalunga data", "Kalunga 原始数据"), "url": "https://doi.org/10.5281/zenodo.2392979"},
        ],
    }


def ear_study(data, schedule, support):
    n = data["participants_scored"]
    if (n != 16 or not data["source_sha256_all_matched"]
            or data["paired_primary_contrast"] != "ear2_mi_minus_scalp2_mi"):
        raise ValueError("Ear EEG study cohort or comparator changed")
    rows = []
    labels = (
        ("ear2_mi", "Ear EEG · two channels", "耳内 EEG · 两通道"),
        ("scalp2_mi", "Scalp EEG · C4 and C3", "头皮 EEG · C4 与 C3"),
        ("scalp3_mi", "Scalp EEG · C4, C3 and Cz", "头皮 EEG · C4、C3 和 Cz"),
        ("ear2_precue", "Ear EEG · before cue", "耳内 EEG · 提示前"),
        ("scalp2_precue", "Two scalp channels · before cue", "头皮两通道 · 提示前"),
        ("wrist2_mi", "Wrist EMG · matched bands", "双腕 EMG · 相同频带"),
        ("wrist2_broad_mi", "Wrist EMG · extended bands", "双腕 EMG · 扩展频带"),
    )
    for key, en, zh in labels:
        m = data["models"][key]
        rows.append(row(text(en, zh), n, "%", m["participant_mean"], m["participant_bootstrap_95"]))
    for key, en, zh in (
        ("ear2_mi_minus_scalp2_mi", "Ear minus scalp · two channels each", "双耳减双头皮 · 通道数匹配"),
        ("ear2_mi_minus_ear2_precue", "Ear EEG · imagery minus pre-cue", "耳内 EEG · 想象期减提示前"),
        ("scalp2_mi_minus_scalp2_precue", "Two scalp channels · imagery minus pre-cue", "头皮双通道 · 想象期减提示前"),
        ("scalp3_mi_minus_scalp2_mi", "Scalp EEG · three minus two channels", "头皮 EEG · 三通道减双通道"),
        ("wrist2_broad_mi_minus_ear2_mi", "Extended-band wrist EMG minus ear EEG", "扩展频带腕电减耳内 EEG"),
        ("wrist2_mi_minus_ear2_mi", "Matched-band wrist EMG minus ear EEG", "相同频带腕电减耳内 EEG"),
    ):
        diff = data["paired_differences"][key]
        rows.append(row(text(en, zh), n, "pp", diff["participant_mean"], diff["participant_bootstrap_95"]))
    if (schedule["raw_blocks_total"] != data["trial_and_block_counts"]["blocks_seen"]
            or schedule["raw_trials_total"] != data["trial_and_block_counts"]["trials_raw"]):
        raise ValueError("Raw schedule control differs from the reviewed cohort")
    dominant = max(schedule["sequence_frequencies_aggregate"], key=lambda sequence: sequence["blocks"])
    if dominant["participants"] != n or dominant["blocks"] != 92:
        raise ValueError("Ear/scalp shared schedule differs from the reviewed cohort")
    if (support["participants"] != n or support["observed_codes"] != schedule["raw_trials_total"]
            or support["positions_with_at_least_two_distinct_participants_for_each_code"] != 0):
        raise ValueError("Unexpected ear/scalp position support")
    positions = support["positions"]
    rows.insert(0, row(text("Raw schedule · block and trial position only", "原始任务表 · 仅用任务块及试次位置"), n, "%",
                    schedule["across_person_ordinal_consensus_balanced_accuracy"], schedule["participant_bootstrap_95"]))
    return {
        "id": "paired-ear-scalp-imagery", "n_participants": n,
        "n_test_windows": data["trial_and_block_counts"]["trials_retained"], "chance_pct": 50,
        "raw_schedule": {key: schedule[key] for key in ("raw_trials_total", "raw_blocks_total",
                         "unique_ordered_whole_block_sequences", "distinct_sequences_observed_in_more_than_one_person")},
        "blocks_with_most_frequent_sequence": dominant["blocks"],
        "schedule_position_support": {k: support[k] for k in ("positions", "unanimous_positions",
                                      "positions_with_at_least_two_distinct_participants_for_each_code")},
        "title": text("Ear and scalp EEG · separating two cued motor imagery conditions", "耳内与头皮 EEG · 区分两种提示运动想象条件"),
        "design": text("Sixteen people have simultaneous bilateral ear EEG, scalp EEG and wrist EMG. On identical trials, compare the two ear channels with C4 and C3. The classifier uses relative mu and beta power from a 1.5-second window. Each person is tested once after fitting on the other 15. The pre-cue and wrist controls use the same labels. The 96 blocks contained four distinct code sequences. One appeared in 92 blocks across all 16 people. Block and trial position alone gave the highest score, so these data cannot establish decoding of intended movement independently of the schedule.",
                       "16 名被试有同步的双耳 EEG、头皮 EEG 和腕部 EMG。在相同试次上，将双耳与 C4、C3 两通道比较。分类器使用 1.5 秒窗内的相对 μ 和 β 频带功率，每次留出一名完整被试。提示前和腕电对照沿用相同标签。96 个任务块只有四种任务码顺序，其中一种覆盖全部 16 人，出现于 92 个块。只用块编号和试次位置就获得了最高分，因此这些结果无法证明可以脱离排程读取运动意图。"),
        "rows": rows,
        "reading": text(f"At none of the {positions} combinations of block and trial position did each code occur in at least two different participants. Two scalp channels outscored the two ear channels. The wrist EMG model with extended bands also exceeded chance. The schedule control predicts the most frequent training code for each block and trial position. The task labels are the two stored numeric codes. The paper and archive README disagree about the hand mapping for processed labels. Consistently exchanging both code names leaves balanced accuracy unchanged. Ear and scalp sensors also differ in location and reference. Wrist EMG covers only the recorded muscles.",
                        f"按块和试次序号对齐后，{positions} 个位置中没有一个位置的两个任务码都各自出现于至少两名不同被试。在相同试次上，头皮双通道优于双耳。扩展频带腕电分数也高于机会水平。时间表对照按块编号和试次位置，预测其余被试在相同位置最常出现的任务码。论文与归档 README 对预处理标签的左右手说明相反，本分析使用原始文件的两个数字任务码。统一互换两类名称不影响平衡准确率。两套脑电传感器的位置和参考方式不同，腕电对照也只覆盖记录到的肌肉。"),
        "references": [
            {"label": text("Hosseini et al. · dataset (CC BY 4.0)", "Hosseini 等 · 数据集（CC BY 4.0）"), "url": "https://doi.org/10.17605/OSF.IO/TQ4U8"},
            {"label": text("Data descriptor", "原始数据论文"), "url": "https://doi.org/10.1038/s41597-026-08763-2"},
        ],
    }


def toeplitz_study(data, replay):
    n = data["participants"]
    if data["doi"] != "10.18112/openneuro.ds006593.v1.0.0" or (n, data["trials"], data["features"]) != (21, 2520, 380):
        raise ValueError("Unexpected P300 data or feature set")
    if (replay["participant_count"] != n or replay["aggregate_metrics"] != data["metrics"]
            or not replay["all_observed_intervals_matched"]):
        raise ValueError("Independent Toeplitz replay differs from the pinned cohort")
    rows = []
    for statistic, unit, delta_unit, name_en, name_zh in (
        ("auroc", "AUROC", "delta AUROC", "AUROC", "AUROC"),
        ("balanced_accuracy", "%", "pp", "balanced accuracy", "平衡准确率"),
    ):
        for key, en, zh in (("toeplitz", "ToeplitzLDA", "ToeplitzLDA"),
                            ("shrinkage", "Shrinkage LDA", "收缩 LDA"),
                            ("toeplitz_minus_shrinkage", "Toeplitz minus shrinkage LDA", "ToeplitzLDA 减收缩 LDA")):
            m = data["metrics"][key][statistic]
            rows.append(row(text(en + " · " + name_en, zh + " · " + name_zh), n,
                            delta_unit if key == "toeplitz_minus_shrinkage" else unit, m["mean"], m["ci95"]))
        for key, en, zh in (("toeplitz", "ToeplitzLDA", "ToeplitzLDA"), ("shrinkage", "Shrinkage LDA", "收缩 LDA")):
            m = data["negative_controls"][key][statistic]
            for stat, agg_en, agg_zh in (("mean", "mean", "均值"), ("p95", "95th percentile", "第 95 百分位数")):
                rows.append(row(text(f"{en} · shifted-label {name_en} {agg_en}",
                                     f"{zh} · 标签移位对照 {name_zh}{agg_zh}"), n, unit, m[stat]))
    rows.extend([
        row(text("Post hoc · later event onset as score", "事后核查 · 直接按事件时间排序"), n, "AUROC", replay["posthoc_later_onset_auroc"]),
        row(text("Post hoc · target fraction at selected trial position", "事后核查 · 按筛选后位置估计靶刺激比例"),
            n, "AUROC", replay["posthoc_loso_selected_event_ordinal_auroc"]),
    ])
    overlap, pairs = replay["adjacent_selected_windows_overlap"], replay["adjacent_selected_pairs"]
    return {
        "id": "p300-toeplitz-lda", "n_participants": n, "n_test_windows": data["trials"],
        "title": text("Visual P300 · does sharing covariance across time lags help?", "视觉 P300 · 按时间间隔共享协方差能提高区分度吗？"),
        "design": text("Twenty-one people each contribute 60 target and 60 nontarget trials. Both classifiers use the same 19 electrodes and twenty 50 ms bins in the first second after the stimulus. Five folds hold out whole people. ToeplitzLDA constrains and tapers the time-lag covariance blocks. Its comparator uses the authors’ unstructured shrinkage LDA.",
                       "21 名被试各有 60 个靶刺激和 60 个非靶刺激试次。两种分类器使用相同的 19 个电极，将刺激后一秒分为 20 个 50 毫秒的时间段，按整人五折留出。ToeplitzLDA 在协方差估计中对相同时间间隔的块共享估计，再按间隔加权；对照为作者提供的无此约束的收缩 LDA。"),
        "rows": rows,
        "controls": {"n_participants": n, "training_label_shift_draws": data["train_label_circular_shift_replicates"],
                     "overlapping_adjacent_selected_windows": overlap, "adjacent_selected_pairs": pairs},
        "reading": text(f"Both paired intervals favor unstructured shrinkage on this split. For the 19 negative controls, labels shift cyclically within training recordings and test labels stay fixed. Of {pairs:,} adjacent selected trial pairs, {overlap:,} share samples. A post hoc check predicts from the other 20 people’s target fraction at each position in the label-balanced subset. Deployment cannot recover that position without the labels. Neither EEG model used trial position, and this check cannot identify the cause of either score. Validation used the prepared epochs and original headers.",
                        f"两项配对区间都支持无时间约束的收缩估计。19 次对照在训练记录内循环平移标签，测试标签不变。{pairs:,} 对相邻保留试次中，{overlap:,} 对共享采样点。事后核查按标签平衡筛选后，再用其他 20 人在相同位置的靶刺激比例预测。实际部署时缺少标签，无法得到这一位置。两种 EEG 模型均未输入试次序号。此核查也无法判定两种模型得分的成因。验证使用了准备好的波形窗和原始文件头。"),
        "references": [
            {"label": text("OpenNeuro ds006593 (CC0)", "OpenNeuro ds006593（CC0）"), "url": "https://doi.org/10.18112/openneuro.ds006593.v1.0.0"},
            {"label": text("ToeplitzLDA method", "ToeplitzLDA 方法论文"), "url": "https://doi.org/10.1088/1741-2552/ac9c98"},
        ],
    }


def build_exports():
    manifest = json.loads((REVIEW / "external-benchmarks-inputs.json").read_text())
    base = ROOT / "research/next_bench_20261212"
    inputs = {}
    for rel, expected in manifest["input_sha256"].items():
        path = (base / rel).resolve()
        if base.resolve() not in path.parents or path.suffix != ".json":
            raise ValueError("Invalid benchmark receipt path")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"Benchmark receipt checksum mismatch: {rel}")
        inputs[rel] = json.loads(raw)
    cog = inputs["cog/aggregate.json"]
    kalunga = inputs["kalunga/aggregate.json"]
    studies = [cog_study(cog), minirocket_study(inputs["model_run/aggregate.json"]), kalunga_study(kalunga)]
    if "checkpoint/kalunga-results.json" in inputs:
        validation = inputs["reviews/braincodes-replay.json"]
        if (validation["status"] != "passed" or validation["permutations"] != 199
                or validation["aggregate_sha256"] != manifest["input_sha256"]["checkpoint/kalunga-results.json"]):
            raise ValueError("Independent BrainCodes replay differs from the pinned result")
        studies.append(braincodes_study(inputs["checkpoint/kalunga-results.json"], kalunga))
    if "ear_mi/aggregate.json" in inputs:
        validation = inputs["reviews/ear-replay.json"]
        if (validation["status"] != "passed" or not validation["schedule_counts_and_loso_control_matched"]
                or not validation["all_reported_model_and_contrast_intervals_matched"]
                or validation["aggregate_sha256"] != manifest["input_sha256"]["ear_mi/aggregate.json"]
                or validation["schedule_sha256"] != manifest["input_sha256"]["ear_mi/schedule.json"]):
            raise ValueError("Independent ear/scalp replay differs from the pinned inputs")
        support = inputs["reviews/ear-schedule-support.json"]
        if support["schedule_sha256"] != validation["schedule_sha256"]:
            raise ValueError("Ear/scalp position support uses a different schedule")
        studies.append(ear_study(inputs["ear_mi/aggregate.json"], inputs["ear_mi/schedule.json"], support))
    if "toeplitz/aggregate.json" in inputs:
        replay = inputs["reviews/toeplitz-replay.json"]
        if replay["aggregate_sha256"] != manifest["input_sha256"]["toeplitz/aggregate.json"]:
            raise ValueError("Toeplitz replay points to a different input")
        studies.append(toeplitz_study(inputs["toeplitz/aggregate.json"], replay))
    if [s["id"] for s in studies] != manifest["study_ids"]:
        raise ValueError("Study selection differs from the reviewed release")
    document = {
        "schema_version": "bci-report-external-benchmarks-v1",
        "release_id": RELEASE, "release_date": "2026-12-12",
        "input_sha256": manifest["input_sha256"],
        "studies": studies,
        "intake_checks": intake_checks(inputs["scanlon/technical-summary.json"], inputs["wang/technical-summary.json"]),
    }
    if "pursue/technical-summary.json" in inputs:
        document["intake_checks"].append(pursue_intake(inputs["pursue/technical-summary.json"]))
    translations = {}

    def localize(node):
        if isinstance(node, list):
            return [localize(item) for item in node]
        if isinstance(node, dict):
            if set(node) == {"en", "zh"}:
                if translations.setdefault(node["en"], node["zh"]) != node["zh"]:
                    raise ValueError("Conflicting translation: " + node["en"])
                return node["en"]
            return {key: localize(value) for key, value in node.items()}
        return node

    public = localize(document)
    validate_public(public)
    assert_valid_cohorts(public, require_explicit_subanalysis_count=True)
    return public, translations


def serialize(document):
    return (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def serialized_export():
    public, _ = build_exports()
    return serialize(public)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the served copies with the pinned receipts")
    args = parser.parse_args()
    public, translations = build_exports()
    raw = serialize(public)
    artifacts = dict.fromkeys(OUTPUTS, raw)
    artifacts[TRANSLATIONS] = serialize(translations)
    for path, desired in artifacts.items():
        if args.check:
            if path.read_bytes() != desired:
                parser.exit(1, f"Stale export: {path.relative_to(ROOT)}\n")
        else:
            path.write_bytes(desired)
    print(FILENAME, hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
