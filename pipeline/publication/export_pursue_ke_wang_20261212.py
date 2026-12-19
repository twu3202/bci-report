"""Build the three-study release from frozen, reviewed cohort summaries."""

import argparse
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from .cohort_guard import assert_valid_cohorts
    from .export_external_benchmarks_20261212 import row, serialize, text
    from .export_snapshot import validate_public
else:
    from cohort_guard import assert_valid_cohorts
    from export_external_benchmarks_20261212 import row, serialize, text
    from export_snapshot import validate_public

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "research/three_bench_20261212"
MANIFEST = ROOT / "research/publication_review_20261212/pursue-ke-wang-inputs.json"
RELEASE = "pursue-ke-wang-20261212"
FILENAME = RELEASE + ".json"
STUDIES = ("pursue", "ke", "wang")
OUTPUTS = [ROOT / "site" / where / "data" / FILENAME for where in ("src", "public")]
TRANSLATIONS = ROOT / "site/src/data/pursue-ke-wang-zh-20261212.json"


def title(en, zh, rows, note_en, note_zh):
    return {"title": text(en, zh), "note": text(note_en, note_zh), "rows": rows}


def ref(en, zh, url):
    return {"label": text(en, zh), "url": url}


def read_inputs():
    raw = MANIFEST.read_bytes()
    manifest = json.loads(raw)
    if manifest["studies"] != list(STUDIES) or manifest["release_id"] != RELEASE:
        raise ValueError("The release requires the entire registered cohort of three studies")
    sources = {}
    checks = {}
    ke_inputs = {}
    review_files = manifest["review_files"]
    if set(review_files) != set(STUDIES):
        raise ValueError("Missing independent study review")
    for name, expected in manifest["input_sha256"].items():
        path = (RESEARCH / name).resolve()
        if RESEARCH.resolve() not in path.parents:
            raise ValueError("Invalid receipt path")
        value = path.read_bytes()
        if hashlib.sha256(value).hexdigest() != expected:
            raise ValueError("Changed release input: " + name)
        if name in (
            "ke/extraction.json",
            "ke/alignment.json",
            "reviews/ke-shift-alignment.json",
            "ke/calibration-sensitivity.json",
            "ke/window-sensitivity.json",
        ):
            ke_inputs[name] = json.loads(value)
        if name.endswith("/aggregate.json"):
            sources[name.split("/")[0]] = json.loads(value)
        if name == "pursue/equal-prior.json":
            checks["equal_prior"] = json.loads(value)
        if name == "reviews/pursue-prior-replay.json":
            checks["prior_replay"] = json.loads(value)
        if name == "reviews/pursue-threshold.json":
            checks["pursue_threshold"] = json.loads(value)
        for slug, receipt in review_files.items():
            if name == receipt:
                checks[slug] = json.loads(value)
    if set(sources) != set(STUDIES):
        raise ValueError("Missing study results")
    for slug in STUDIES:
        aggregate = manifest["input_sha256"][slug + "/aggregate.json"]
        if slug not in checks or checks[slug]["aggregate_sha256"] != aggregate:
            raise ValueError(f"Independent replay uses different {slug} results")
    if len(ke_inputs) != 5:
        raise ValueError("Missing Ke source or spectral-check inputs")
    if (
        ke_inputs["ke/calibration-sensitivity.json"]["aggregate_sha256"]
        != manifest["input_sha256"]["ke/aggregate.json"]
    ):
        raise ValueError("Ke calibration sensitivity uses a different primary result")
    if (
        ke_inputs["ke/window-sensitivity.json"]["aggregate_sha256"]
        != manifest["input_sha256"]["ke/aggregate.json"]
    ):
        raise ValueError("Ke window sensitivity uses a different primary result")
    if checks["pursue_threshold"]["aggregate_sha256"] != manifest["input_sha256"]["pursue/aggregate.json"]:
        raise ValueError("PURSUE threshold check uses a different primary result")
    for label in ("equal_prior", "prior_replay"):
        if checks[label]["aggregate_sha256"] != manifest["input_sha256"]["pursue/aggregate.json"]:
            raise ValueError("PURSUE held-out decision rule uses a different result")
    return sources, checks, ke_inputs, manifest, hashlib.sha256(raw).hexdigest()


def signed(value, decimals, percent=False):
    scale = 100 if percent else 1
    return f"{value * scale:+.{decimals}f}".replace("-", "−")


def pursue(data, review, threshold, equal_prior, prior_replay):
    if (
        data["doi"] != "10.18112/openneuro.ds007056.v1.1.1"
        or data["n_development_only"] != 2
        or sum(data["test_people_per_fold"]) != data["n_scored"]
        or data["primary"] != "full/toeplitz_minus_shrinkage"
    ):
        raise ValueError("PURSUE cohort or primary endpoint changed")
    models = {
        "shrinkage": ("Shrinkage LDA", "收缩 LDA"),
        "toeplitz": ("ToeplitzLDA", "ToeplitzLDA"),
        "xdawn": ("xDAWN + shrinkage LDA", "xDAWN + 收缩 LDA"),
        "ordinal": ("Stimulus position", "刺激序号"),
        "code_tens": ("Tens digit alone", "仅刺激码十位"),
        "code_ones": ("Ones digit alone", "仅刺激码个位"),
    }
    windows = {
        "full": ("0–800 ms", "0–800 毫秒"),
        "early": ("0–200 ms", "0–200 毫秒"),
        "prestim": ("Pre-stimulus shape, −200–0 ms", "刺激前波形，−200 至 0 毫秒"),
        "rt400_full": ("Late-response subset, 0–800 ms", "迟反应子集，0–800 毫秒"),
        "rt400_early": ("Late-response subset, 0–400 ms", "迟反应子集，0–400 毫秒"),
        "native_full": ("0–800 ms without baseline subtraction", "不减基线的 0–800 毫秒窗"),
        "prestim_level": ("Pre-stimulus channel means", "刺激前通道均值"),
        "control": ("Recorded schedule", "记录排程"),
    }

    def add(rows, label, stat, difference=False, auc_only=False):
        for metric, en, zh, unit in (
            ("auroc", "AUROC", "AUROC", "delta AUROC" if difference else "AUROC"),
            ("balanced_accuracy", "balanced accuracy", "平衡准确率", "pp" if difference else "%"),
        ):
            if auc_only and metric != "auroc":
                continue
            v = stat[metric]
            rows.append(
                row(text(label[0] + " · " + en, label[1] + " · " + zh), stat["people"], unit, v["mean"], v["ci95"])
            )

    main_rows, other = [], []
    metrics, pairs = data["metrics"], data["paired_differences"]
    for name in ("shrinkage", "toeplitz", "xdawn"):
        add(main_rows, models[name], metrics["full/" + name])
    for name in ("toeplitz", "xdawn"):
        contrast = pairs["full/" + name + "_minus_shrinkage"]
        en, zh = models[name]
        add(main_rows, (en + " minus shrinkage LDA", zh + " 减收缩 LDA"), contrast, difference=True, auc_only=True)
    primary = pairs[data["primary"]]["auroc"]
    mean, (lo, hi) = primary["mean"], primary["ci95"]
    cutoff_ba = [metrics["full/" + m]["balanced_accuracy"]["mean"] * 100 for m in ("shrinkage", "xdawn")]
    rt_short = metrics["rt400_early/shrinkage"]
    rt_long = metrics["rt400_full/shrinkage"]
    rt_delta = pairs["shrinkage/rt400_full_minus_rt400_early"]
    for label, value in (
        (("Shrinkage LDA · late-response subset 0–400 ms", "收缩 LDA · 迟反应子集 0–400 毫秒"), rt_short),
        (("Shrinkage LDA · same trials 0–800 ms", "收缩 LDA · 同批试次 0–800 毫秒"), rt_long),
    ):
        add(main_rows, label, value, auc_only=True)
    add(
        main_rows,
        ("Shrinkage LDA · late-response subset, long minus short", "收缩 LDA · 迟反应子集，长窗减短窗"),
        rt_delta,
        True,
        True,
    )
    groups = [
        title(
            "Full-window ranking, fixed-threshold accuracy and late-response trials",
            "主要比较 · 全窗排序、固定阈值准确率与迟反应试次",
            main_rows,
            "AUROC measures target ranking. Balanced accuracy uses the authors’ fixed zero-score threshold and gives both classes equal weight. The final three rows use identical late-response trials and name their own eligible cohort.",
            "AUROC 衡量靶与非靶试次的排序，平衡准确率在作者默认的零分阈值下对两类等权。末三行均取同一批迟反应试次，并列出具备两类试次的实际人数。",
        )
    ]
    for window, wlabel in windows.items():
        rows = []
        for name, label in models.items():
            k = f"{window}/{name}"
            if k in metrics:
                add(rows, label, metrics[k])
            k = f"{window}/{name}_minus_shrinkage"
            if k in pairs:
                add(rows, (label[0] + " minus shrinkage LDA", label[1] + " 减收缩 LDA"), pairs[k], True)
        if rows:
            groups.append(
                title(
                    *wlabel,
                    rows,
                    "Means and 95% intervals resample held-out participants with fixed predictions.",
                    "均值和 95% 区间以留出被试为单位，以各折已经得到的预测为条件。",
                )
            )
    contrasts = (("full", "early"), ("full", "prestim"), ("rt400_full", "rt400_early"), ("native_full", "full"))
    for a, b in contrasts:
        for name, (en, zh) in models.items():
            k = f"{name}/{a}_minus_{b}"
            if k in pairs:
                add(
                    other,
                    (
                        f"{en} · {windows[a][0]} minus {windows[b][0]}",
                        f"{zh} · {windows[a][1]} 减 {windows[b][1]}",
                    ),
                    pairs[k],
                    True,
                )
    groups.append(
        title(
            "Paired window contrasts",
            "同一被试的窗口差值",
            other,
            "The two late-response windows use the same selected trials in training and testing.",
            "迟反应比较的两个时窗在训练和测试中各自使用相同的入选试次。",
        )
    )
    threshold_rows = []
    for key, v in threshold["results"].items():
        en, zh = models[key]
        for field, le, lz in (
            ("participant_mean_target_recall", "target recall", "靶刺激召回率"),
            ("participant_mean_nontarget_recall", "nontarget recall", "非靶刺激召回率"),
            ("participant_mean_predicted_target_rate", "fraction predicted target", "判为靶刺激的比例"),
        ):
            threshold_rows.append(row(text(en + " · " + le, zh + " · " + lz), data["n_scored"], "%", v[field]))
    groups.insert(
        1,
        title(
            "Post hoc · recalls at the default threshold",
            "事后核查 · 默认阈值的分类召回率",
            threshold_rows,
            "Positive scores are classified as target. Each participant receives equal weight.",
            "分数大于零判为靶刺激，各人等权。",
        ),
    )
    source_threshold = threshold["results"]["shrinkage"]
    hits = source_threshold["participant_mean_target_recall"] * 100
    rejects = source_threshold["participant_mean_nontarget_recall"] * 100
    missed = source_threshold["people_with_zero_true_positive_predictions"]
    x_hits = threshold["results"]["xdawn"]["participant_mean_target_recall"] * 100
    sensitivity = []
    if (
        equal_prior["n_people"] != data["n_scored"]
        or not equal_prior["no_target_calibration_refit_or_threshold_search"]
    ):
        raise ValueError("PURSUE prior sensitivity changed cohort or fitting procedure")
    for key in ("shrinkage", "toeplitz", "xdawn"):
        first = equal_prior["result"]["full/" + key]
        checked = prior_replay["results"][key]
        if not checked["within_person_ranks_unchanged"]:
            raise ValueError("PURSUE ranking changed after prior adjustment")
        for field, en, zh in (
            ("balanced_accuracy", "balanced accuracy", "平衡准确率"),
            ("target_recall", "target recall", "靶刺激召回率"),
            ("nontarget_recall", "nontarget recall", "非靶刺激召回率"),
            ("paired_ba_minus_default", "change from default · balanced accuracy", "相对默认阈值的平衡准确率差"),
        ):
            result = first[field]
            check = checked["balanced_accuracy_change" if field == "paired_ba_minus_default" else field]
            for a, b in zip([result["mean"], *result["ci95"]], [check["mean"], *check["ci95"]], strict=True):
                if not math.isclose(a, b, abs_tol=1e-10):
                    raise ValueError(
                        "PURSUE equal-prior estimates differ between source and independent reconstruction"
                    )
            sensitivity.append(
                row(
                    text(models[key][0] + " · " + en, models[key][1] + " · " + zh),
                    equal_prior["n_people"],
                    "pp" if field == "paired_ba_minus_default" else "%",
                    result["mean"],
                    result["ci95"],
                )
            )
    groups.insert(
        2,
        title(
            "Post hoc · equal class priors without test calibration",
            "事后核查 · 固定两类等先验",
            sensitivity,
            "We retained the fitted models and used each training fold’s class frequencies to shift its scores to a 50:50 prior. No held-out labels entered the decision rule or any threshold search. The constant shift preserves within-person rankings and AUROC.",
            "保持模型拟合结果，每折只用训练集的类别频数调整分数，使两类先验各为 50%。没有使用留出标签选阈值，也未重新训练模型。同一人所有分数都平移相同常量，因此排序与 AUROC 保持一致。",
        ),
    )
    timing = review["posthoc_later_first_response_auroc"]
    groups.append(
        title(
            "Post hoc · recorded response time alone",
            "事后核查 · 仅用记录的反应时长",
            [
                row(
                    text("Longer first response as the target score", "按首次反应时长由短到长预测靶刺激"),
                    timing["people"],
                    "AUROC",
                    timing["mean"],
                    timing["ci95"],
                )
            ],
            f"Descriptive check on {timing['trials']:,} trials with a linked response marker. Participants need both classes. It uses post-stimulus behavioral information.",
            f"在 {timing['trials']:,} 个能关联到反应标记的试次上作描述性核查，参与统计的被试需同时有两类试次。该指标使用刺激后的行为信息。",
        )
    )
    n = data["n_scored"]
    counts = data["class_counts"]
    trials = sum(counts.values())
    responses = sum(v["first_marker_in_0_800"] for v in data["class_response_audit"].values())
    return {
        "id": "pursue",
        "short_title": text("PURSUE · response timing", "PURSUE · 反应时序"),
        "title": text(
            "PURSUE · covariance models and response timing in visual oddball trials",
            "PURSUE · 反应时序如何影响靶刺激识别？",
        ),
        "finding": text(
            f"Ordinary shrinkage LDA had the highest 800 ms AUROC. ToeplitzLDA minus shrinkage LDA was {signed(mean,3)} AUROC (95% paired interval {signed(lo,3)} to {signed(hi,3)}). At the fixed decision threshold, balanced accuracy was {cutoff_ba[0]:.2f}% for shrinkage LDA and {cutoff_ba[1]:.2f}% for xDAWN. Shrinkage LDA recalled {hits:.2f}% of targets and {rejects:.2f}% of nontargets, with zero true positives in {missed}/{n} people. Target recall with xDAWN was {x_hits:.2f}%.",
            f"普通收缩 LDA 在 800 毫秒窗的 AUROC 最高。ToeplitzLDA 减普通收缩 LDA 的 AUROC 配对差为 {signed(mean,3)}，95% 区间为 {signed(lo,3)} 至 {signed(hi,3)}。在默认决策阈值下，普通收缩 LDA 的平衡准确率为 {cutoff_ba[0]:.2f}%，xDAWN 为 {cutoff_ba[1]:.2f}%。普通收缩 LDA 的靶刺激召回率为 {hits:.2f}%，非靶刺激召回率为 {rejects:.2f}%，{n} 人中有 {missed} 人一个靶刺激也没判中。xDAWN 的靶刺激召回率为 {x_hits:.2f}%。",
        ),
        "design": text(
            f"Five folds held out complete people. The scored cohort contributed {n:,} people and {trials:,} trials ({counts['target']:,} targets). Two development participants were excluded. All three decoders used the same electrodes and natural class counts. The xDAWN filters were fitted using training data.",
            f"五折均按整人划分。排除两名开发先导被试后，实际评分 {n:,} 人、{trials:,} 个试次，其中靶刺激 {counts['target']:,} 个。三种解码器使用相同的电极并保留自然类别比例。xDAWN 空间滤波器只用训练数据拟合。",
        ),
        "limitations": text(
            f"A response marker followed {responses:,} stimuli in the first 800 ms. Motor preparation can precede that marker. In {rt_delta['people']} people with both classes in the late-response subset, extending the window from 400 to 800 ms raised shrinkage-LDA AUROC from {rt_short['auroc']['mean']:.3f} to {rt_long['auroc']['mean']:.3f}. That comparison selects trials by observed response time, and the digit controls use only one part of the stimulus code. The full code already specifies the target label.",
            f"{responses:,} 个刺激后 800 毫秒内出现反应标记，运动准备也可能早于标记。按已观测到的反应时间选出迟反应试次后，有 {rt_delta['people']} 人同时具备两类试次。对同一批数据，普通收缩 LDA 从 400 毫秒窗的 AUROC {rt_short['auroc']['mean']:.3f} 升至 800 毫秒窗的 {rt_long['auroc']['mean']:.3f}。刺激码对照分别只读取一个数位，完整刺激码本身已确定标签。",
        ),
        "n_participants": n,
        "n_trials": trials,
        "class_counts": counts,
        "response_markers_0_800_ms": responses,
        "groups": groups,
        "references": [
            ref(
                "Couperus, Bukach and Reed · PURSUE 1.1.1 (CC0)",
                "Couperus、Bukach 与 Reed · PURSUE 1.1.1（CC0）",
                "https://doi.org/" + data["doi"],
            ),
            ref("ToeplitzLDA method", "ToeplitzLDA 方法论文", "https://doi.org/" + data["method_doi"]),
        ],
    }


def ke(data, additional):
    extraction = additional["ke/extraction.json"]
    power = additional["ke/alignment.json"]
    shifted = additional["reviews/ke-shift-alignment.json"]

    if (
        data["source"] != "10.6084/m9.figshare.26764735.v8"
        or data["experiment"] != 2
        or set(data["conditions"]) != {"DFSP", "DFDP"}
        or data["target_order"] != list(range(1, 9))
    ):
        raise ValueError("Unexpected Ke experiment or targets")
    names = {
        "cca": ("Frequency CCA", "频率 CCA"),
        "template": ("Single-block template", "单块模板"),
        "etrca": ("Ensemble TRCA", "集成 TRCA"),
        "tdca": ("TDCA", "TDCA"),
        "ordinal": ("Trial position alone", "仅用试次位置"),
    }

    def measure(label, n, value, interval=None, diff=False):
        return row(
            text(*label),
            n,
            "pp" if diff else "%",
            value / 100,
            [v / 100 for v in interval] if interval is not None else None,
        )

    groups, featured, labels, settings = [], [], [], data["settings"]
    # This page uses a fixed representative duration and calibration size. The remaining
    # settings are displayed in full, so cohort support and calibration budget stay visible.
    for x in settings:
        cond, win, count = x["condition"], x["window_s"], x["calibration_blocks"]
        n = x["participants"]
        if n < 2:
            raise ValueError("Insufficient aggregate support for a Ke comparison")
        eligible = x["test_trials"]
        if count == "all":
            low, high = x["calibration_blocks_range"]
            cal_en = f"all other blocks ({low}–{high})"
            cal_zh = f"其余全部校准块（{low}–{high} 个）"
        else:
            cal_en = f"{count} calibration {'block' if count == 1 else 'blocks'}"
            cal_zh = f"{count} 个校准块"
        calibration = "template" if count == 1 else "etrca"
        featured_setting = win == 1.0 and count == 2
        primary_rows = []
        pair_rows = []
        for key, v in x["methods"].items():
            en, zh = names[key]
            primary_rows.append(
                measure((en + " · eight targets", zh + " · 八分类"), n, v["ba_pct"], v["ba_ci95_pct"])
            )
            if featured_setting and key in ("cca", calibration, "ordinal"):
                featured.append(measure((cond + " · " + en, cond + " · " + zh), n, v["ba_pct"], v["ba_ci95_pct"]))
            for a, b in data["paired_targets"]:
                for metric, me, mz in (
                    ("forced", "two-choice accuracy", "二选一准确率"),
                    ("correct", "correct among eight", "八选一判对"),
                    ("swap", "swapped partner among eight", "八选一误选互换目标"),
                ):
                    value = v[f"pair_{a}_{b}_{metric}_pct"]
                    pair_rows.append(measure((f"{en} · {a}/{b} · {me}", f"{zh} · {a}/{b} · {mz}"), n, value))
        for key, v in x["paired_vs_cca"].items():
            en, zh = names[key]
            label = (en + " minus frequency CCA", zh + " 减频率 CCA")
            primary_rows.append(measure(label, n, v["ba_delta_pp"], v["ci95_pp"], True))
            if featured_setting and key == calibration:
                delta = v["ba_delta_pp"]
                labels.append((cond, delta))
                featured.append(
                    measure((cond + " · " + label[0], cond + " · " + label[1]), n, delta, v["ci95_pp"], True)
                )
        groups.append(
            title(
                f"{cond} · {win:g} s · {cal_en}",
                f"{cond} · {win:g} 秒 · {cal_zh}",
                primary_rows + pair_rows,
                f"{eligible:,} held-out trials. Each forced-choice pair has {x['pair_test_trials_each']:,} trials. The swap rate counts selection of the partner when all eight targets are available. Intervals for individual pair rates were not estimated.",
                f"{eligible:,} 个留出试次，每组二选一目标对有 {x['pair_test_trials_each']:,} 个试次。互换率统计八个备选目标都可选时误选配对另一目标的比例。逐对比例未估计区间。",
            )
        )
    if set(c for c, _ in labels) != {"DFSP", "DFDP"}:
        raise ValueError("The selected one-second paired settings are unavailable")
    retained = {
        s["condition"]: s["test_trials"] for s in settings if s["window_s"] == 1 and s["calibration_blocks"] == 2
    }
    source_total = sum(c["original_event_rows"] for c in extraction["conditions"].values())
    omitted = source_total - sum(retained.values())
    blocks = sum(v["complete_eight_target_blocks"] for v in extraction["conditions"].values())
    ordered = sum(v["blocks_with_order_1_through_8"] for v in extraction["conditions"].values())
    excluded_blocks = sum(c["excluded_complete_blocks"] for c in extraction["conditions"].values())
    if omitted != 8 * excluded_blocks:
        raise ValueError("Ke primary setting and source block exclusions disagree")
    alignment_rows = []
    for condition in ("DFSP", "DFDP"):
        spectral = power["conditions"][condition]
        order_shift = shifted["conditions"][condition]
        n = spectral["participants"]
        if n != order_shift["people"] or spectral["trials"] != retained[condition]:
            raise ValueError("Ke spectral checks have different study support")
        for en, zh, mean, interval in (
            (
                "assigned minus unassigned frequency power (dB)",
                "指定频率减未指定频率的功率（dB）",
                spectral["assigned_minus_unassigned_db"],
                spectral["participant_bootstrap_95_db"],
            ),
            (
                "labeled pairing minus seven shifted pairings (dB)",
                "原始配对减七种移位配对（dB）",
                order_shift["labelled_minus_mean_7_misaligned_db"],
                order_shift["paired_conditional_ci95_db"],
            ),
        ):
            if (
                not all(math.isfinite(v) for v in (mean, *interval))
                or len(interval) != 2
                or interval[0] > interval[1]
            ):
                raise ValueError("Invalid spectral result")
            alignment_rows.append(
                {
                    "label": text(condition + " · " + en, condition + " · " + zh),
                    "n_participants": n,
                    "estimate": mean,
                    "interval_95": interval,
                    "unit": "dB",
                }
            )
        alignment_rows.append(
            measure(
                (condition + " · six frequency sets, macro recall", condition + " · 六组频率集合宏平均召回率"),
                n,
                spectral["six_set_macro_recall_pct"],
            )
        )
        alignment_rows.append(
            measure(
                (condition + " · six frequency sets, overall accuracy", condition + " · 六组频率集合总体准确率"),
                n,
                spectral["six_set_accuracy_pct"],
            )
        )
    groups.insert(
        0,
        title(
            "Frequency power and order-shift checks",
            "频率功率与顺序移位核查",
            alignment_rows,
            "Two-second waveform checks compare assigned and unassigned frequencies, and separately compare the original pairing with seven cyclic shifts. The six-set readout merges the two swapped target pairs.",
            "两秒波形核查分别比较指定与未指定频率的功率，以及原始配对相对七种循环移位配对的差异。六组频率集合的识别将互换的两对目标合并。",
        ),
    )
    sensitivity = additional["ke/calibration-sensitivity.json"]["results"]
    budget_rows = []
    tdca = {}
    for result in sensitivity:
        cond, key = result["condition"], result["method"]
        n = result["participants"]
        if (
            not result["identical_participant_and_test_row_sets"]
            or retained[cond] != result["matched_test_trials"]
        ):
            raise ValueError("Ke calibration comparisons have different supports")
        en, zh = names[key]
        measure_row = measure(
            (
                cond + " · " + en + " · all minus two blocks (post hoc)",
                cond + " · " + zh + " · 全部减两个校准块（事后配对）",
            ),
            n,
            result["ba_delta_pp"],
            result["ci95_pp"],
            True,
        )
        budget_rows.append(measure_row)
        if key == "tdca":
            tdca[cond] = result
            for count, field in ((2, "two_blocks_ba_pct"), ("all", "all_other_blocks_ba_pct")):
                setting = next(
                    s
                    for s in settings
                    if s["window_s"] == 1 and s["condition"] == cond and s["calibration_blocks"] == count
                )
                score = setting["methods"]["tdca"]
                if abs(result[field] - score["ba_pct"]) > 1e-5:
                    raise ValueError("Ke sensitivity and source TDCA scores differ")
                label = "two calibration blocks" if count == 2 else "all other calibration blocks"
                label_zh = "两个校准块" if count == 2 else "其余全部校准块"
                featured.append(
                    measure(
                        (f"{cond} · TDCA · {label}", f"{cond} · TDCA · {label_zh}"),
                        n,
                        score["ba_pct"],
                        score["ba_ci95_pct"],
                    )
                )
            featured.append(measure_row)
    groups.insert(
        0,
        title(
            "Post hoc · calibration budget at one second",
            "事后配对 · 一秒窗的校准量",
            budget_rows,
            "Each difference uses identical held-out trials. The larger calibration set can span different time periods and acquisition conditions.",
            "差值配对相同的留出试次。更多校准块也可能包含更晚的场次及不同记录条件。",
        ),
    )
    by_condition = {"DFSP": [], "DFDP": []}
    outcomes = {
        "ba": ("eight-target accuracy", "八目标平衡准确率"),
        "forced_5_7": ("5/7 two-choice", "5/7 二选一"),
        "forced_6_8": ("6/8 two-choice", "6/8 二选一"),
        "swap_5_7": ("5/7 swap among eight", "八选一误选 5/7 互换目标"),
        "swap_6_8": ("6/8 swap among eight", "八选一误选 6/8 互换目标"),
    }
    for contrast in additional["ke/window-sensitivity.json"]["rows"]:
        condition = contrast["condition"]
        en, zh = names[contrast["method"]]
        setting = contrast["contrast"]
        short, rest = setting.split(" s minus ")
        long, budget = rest.split(" s at ")
        cal_zh = {"2 blocks": "两个校准块", "all blocks": "其余全部校准块"}[budget]
        if contrast["test_trials"] != retained[condition]:
            raise ValueError("Ke post-hoc window contrast has different trial support")
        for key, values in contrast["outcomes"].items():
            metric_en, metric_zh = outcomes[key]
            label = (f"{en} · {setting} · {metric_en}", f"{zh} · {cal_zh} · {short} 秒减 {long} 秒 · {metric_zh}")
            by_condition[condition].append(
                measure(label, contrast["people"], values["difference_pp"], values["paired_95_pp"], True)
            )
    for condition, rows in by_condition.items():
        groups.append(
            title(
                f"{condition} · post hoc window contrasts",
                f"{condition} · 事后窗口差值",
                rows,
                "Shorter minus longer window on matched trials. Intervals resample participants. The swap outcome counts selection of the wrong partner in the eight-target task.",
                "在相同试次上计算短窗减长窗，区间按人重抽样。互换指标为八目标任务中误选配对另一项的比例。",
            )
        )
    headline = dict(labels)
    order = {
        s["condition"]: s["methods"]["ordinal"]["ba_pct"]
        for s in settings
        if s["window_s"] == 1 and s["calibration_blocks"] == 2
    }
    groups.insert(
        0,
        title(
            "Eight targets · one second, two blocks and all remaining blocks",
            "八分类 · 一秒窗、两个校准块与其余全部校准块",
            featured,
            "This fixed setting displays the EEG comparison next to the schedule-only control for both conditions. The eTRCA versus CCA comparison uses two calibration blocks. TDCA is shown at both budgets, and its paired change is a post hoc comparison.",
            "在两种刺激条件的同一固定设置下，并列显示 EEG 比较和试次位置对照。eTRCA 与 CCA 的比较使用两个校准块。TDCA 展示两种校准量，校准量差值为事后配对比较。",
        ),
    )
    return {
        "id": "ke",
        "short_title": text("Ke · binocular targets", "Ke · 双眼目标"),
        "title": text(
            "Ke · distinguishing frequency pairs exchanged between the eyes", "Ke · 能否区分左右眼互换的频率对？"
        ),
        "finding": text(
            f"With a one-second window and two calibration blocks, ensemble TRCA minus frequency CCA was {signed(headline['DFSP'],2)} pp in DFSP and {signed(headline['DFDP'],2)} pp in DFDP. With all other blocks, TDCA rose from {tdca['DFSP']['two_blocks_ba_pct']:.2f}% to {tdca['DFSP']['all_other_blocks_ba_pct']:.2f}% (DFSP) and from {tdca['DFDP']['two_blocks_ba_pct']:.2f}% to {tdca['DFDP']['all_other_blocks_ba_pct']:.2f}% (DFDP).",
            f"在一秒窗、两个校准块下，集成 TRCA 减频率 CCA 的八分类差值在 DFSP 为 {signed(headline['DFSP'],2)} pp，在 DFDP 为 {signed(headline['DFDP'],2)} pp。从两个校准块增加到其余全部块时，TDCA 在 DFSP 从 {tdca['DFSP']['two_blocks_ba_pct']:.2f}% 升至 {tdca['DFSP']['all_other_blocks_ba_pct']:.2f}%，在 DFDP 从 {tdca['DFDP']['two_blocks_ba_pct']:.2f}% 升至 {tdca['DFDP']['all_other_blocks_ba_pct']:.2f}%。",
        ),
        "design": text(
            f"DFSP presents different frequencies to the two eyes with the same initial phase. DFDP uses different frequencies and opposite initial phases. Experiment 2 contributed {data['participants']} distinct people across the two conditions, including {data['participants_both']} in both. Training uses other blocks of the same person. Each complete test block contains all eight targets. Removing {excluded_blocks} blocks with overlapping stimulus intervals excluded {omitted} of {source_total:,} trials at one second, leaving {retained['DFSP']:,} DFSP and {retained['DFDP']:,} DFDP trials. EEG windows start 140 ms after stimulus onset. Durations of 0.5, 1 and 2 seconds are evaluated separately. A single calibration block supports a correlation template, while repeated blocks support ensemble TRCA and TDCA.",
            f"DFSP 指双眼异频同相，DFDP 指双眼异频且初相相反。实验二两个条件共覆盖 {data['participants']} 名不同被试，其中 {data['participants_both']} 人参加两种条件。每次用同一人的其他块训练，完整测试块含全部八个目标。排除 {excluded_blocks} 个刺激区间相互重叠的整块后，一秒窗在原始 {source_total:,} 个试次中剔除 {omitted} 个，DFSP 保留 {retained['DFSP']:,} 个，DFDP 保留 {retained['DFDP']:,} 个。从刺激开始后 140 毫秒取 EEG，分别评测 0.5、1 和 2 秒窗。一个校准块可建立相关模板，重复校准块可拟合集成 TRCA 和 TDCA。",
        ),
        "limitations": text(
            f"At the featured setting, trial position alone scored {order['DFSP']:.2f}% (DFSP) and {order['DFDP']:.2f}% (DFDP). In the archived files, {ordered} of {blocks} retained blocks stored targets in the order 1 through 8. At the same time, power at the assigned frequencies was higher by {power['conditions']['DFSP']['assigned_minus_unassigned_db']:.2f} and {power['conditions']['DFDP']['assigned_minus_unassigned_db']:.2f} dB in the two conditions. The physical presentation order lacks an independent timing check. Targets 5/7 and 6/8 exchange eye frequencies and change phase. Frequency CCA ties both pairs and selects the smaller ID, so its eight-class balanced accuracy has a theoretical ceiling of 6/8 (75%). Target location, phase and eye assignment cannot be separated in this comparison. Offline training can use blocks recorded after the test block.",
            f"同一设置下，只按试次位置预测即得到 DFSP {order['DFSP']:.2f}%、DFDP {order['DFDP']:.2f}%。归档文件的 {blocks} 个保留块中有 {ordered} 个按 1 到 8 的目标顺序存储，指定频率的功率在两种条件下分别高出 {power['conditions']['DFSP']['assigned_minus_unassigned_db']:.2f} 和 {power['conditions']['DFDP']['assigned_minus_unassigned_db']:.2f} dB。实际呈现次序缺少独立时钟核实。目标 5/7、6/8 在调换双眼频率的同时也改变相位。频率 CCA 对互换目标给出相同分数，平分时取较小编号，使这个基线的八分类平衡准确率理论上限为 6/8（75%）。该比较无法分离目标位置、相位和眼别，离线训练也可能使用晚于测试块的校准数据。",
        ),
        "n_participants": data["participants"],
        "source": data["source"],
        "source_trials": source_total,
        "retained_blocks": blocks,
        "archived_blocks_in_target_order": ordered,
        "one_second_trials_per_condition": retained,
        "n_participants_both_conditions": data["participants_both"],
        "groups": groups,
        "references": [
            ref(
                "Ke et al. · Figshare recordings (CC BY 4.0)",
                "Ke 等 · Figshare 原始记录（CC BY 4.0）",
                "https://doi.org/" + data["source"],
            ),
            ref(
                "Ke et al. · data descriptor and reference pipeline",
                "Ke 等 · 数据说明及参考流程",
                "https://doi.org/10.1038/s41597-025-05696-0",
            ),
        ],
    }


def wang(data, review):
    quartets = review["four_trial_groups"]
    if review["four_trial_groups_containing_all_classes"] != quartets:
        raise ValueError("Wang quartet result differs from source replay")
    oracle = review["posthoc_oracle_expected_accuracy_uniform_over_unused_labels"]

    n = data["participants"]
    if (
        n != 15
        or data["objects"] != 45
        or data["primary_contrast"] != "A_minus_B"
        or data["test_trials_per_person"] != {"A": 160, "B": 160, "C": 240}
        or data["neural_seeds"] != [11, 29, 47]
    ):
        raise ValueError("The Wang cohort, stages or neural seeds changed")
    names = {
        "csp": ("CSP + shrinkage LDA", "CSP + 收缩 LDA"),
        "EEGNet": ("EEGNet", "EEGNet"),
        "TCFormer": ("TCFormer", "TCFormer"),
        "motor_cue": ("Motor log band power, after cue", "提示后运动区对数频带功率"),
        "motor_pre": ("Motor log band power, before cue", "提示前运动区对数频带功率"),
        "occipital_cue": ("Occipital log band power, after cue", "提示后枕区对数频带功率"),
        "occipital_pre": ("Occipital log band power, before cue", "提示前枕区对数频带功率"),
        "file_position": ("Trial position alone", "仅用试次位置"),
        "class_prior": ("Training class prior", "训练类别先验"),
        "motor_cue_shuffled": (
            "Training labels shuffled · motor log band power",
            "打乱训练标签 · 运动区对数频带功率",
        ),
    }
    arms = {
        "A": ("Day 1 calibration → day 2 feedback", "第 1 日校准 → 第 2 日反馈"),
        "B": ("Day 2 calibration → day 2 feedback", "第 2 日校准 → 第 2 日反馈"),
        "C": ("Day 1 calibration → day 2 calibration", "第 1 日校准 → 第 2 日校准"),
        "A_minus_B": (
            "Day 1 minus day 2 calibration · same feedback trials",
            "第 1 日减第 2 日校准 · 相同反馈试次",
        ),
    }
    measured = data["results"]
    if set(measured) != set(names):
        raise ValueError("Wang method inventory changed")
    primary, levels, controls, diffs = [], [], [], []
    for name, (en, zh) in names.items():
        for arm, (ae, az) in arms.items():
            value = measured[name][arm]
            r = row(
                text(f"{en} · {ae}", f"{zh} · {az}"),
                n,
                "pp" if arm == "A_minus_B" else "%",
                value["mean"],
                value["ci95"],
            )
            if name in ("csp", "EEGNet", "TCFormer"):
                (primary if arm == "A_minus_B" else levels).append(r)
            else:
                controls.append(r)
    for name, settings in data["method_contrasts"].items():
        first, second = name.split("_minus_")
        for arm, value in settings.items():
            ae, az = arms[arm]
            diffs.append(
                row(
                    text(
                        f"{names[first][0]} minus {names[second][0]} · {ae}",
                        f"{names[first][1]} 减 {names[second][1]} · {az}",
                    ),
                    n,
                    "pp",
                    value["mean"],
                    value["ci95"],
                )
            )
    delta = [signed(measured[name]["A_minus_B"]["mean"], 2, True) for name in ("csp", "EEGNet", "TCFormer")]
    return {
        "id": "wang",
        "short_title": text("Wang · calibration day", "Wang · 校准日"),
        "title": text(
            "Wang MI4 · which calibration day transfers to the same feedback trials?",
            "Wang MI4 · 校准日如何影响同一批反馈试次的识别？",
        ),
        "finding": text(
            f"Same-day calibration improved CSP balanced accuracy. Day one minus day two was {delta[0]} pp for CSP, {delta[1]} pp for EEGNet and {delta[2]} pp for TCFormer on identical feedback trials. The paired intervals for both neural models span zero.",
            f"当天校准提高了 CSP 的平衡准确率。对同一批第 2 日反馈试次，第 1 日减第 2 日校准的差值在 CSP、EEGNet 和 TCFormer 上分别为 {delta[0]}、{delta[1]} 和 {delta[2]} pp，两种神经模型的配对区间都跨零。",
        ),
        "design": text(
            "All 15 people contributed two labeled calibration sessions of 240 trials each and 160 shared day-two feedback trials. Models were fitted separately within each person. The three-model comparison uses the same eight motor electrodes and 0.5–1.5 s cue-relative window. Neural results average three initializations within participant before averaging across people.",
            "15 人均提供两个校准日各 240 个有标签试次，以及共同测试的 160 个第 2 日反馈试次。每人的模型分别拟合。三种主要方法使用相同的八个运动区电极及提示后 0.5–1.5 秒窗。神经网络先在每人内平均三次初始化的结果，再等权平均各人。",
        ),
        "limitations": text(
            f"The day-two model receives labeled calibration on the feedback day. All {quartets:,} consecutive groups of four trials contained one trial per class. With earlier true labels, guessing uniformly among unused classes has {oracle*100:.2f}% expected accuracy. This theoretical check uses information unavailable to the EEG decoders. Recorded epochs do not provide a continuous cursor clock or trajectory.",
            f"第 2 日模型使用反馈当天的有标签校准。按顺序每四个试次分组，{quartets:,} 组均恰好每类一次。如果已知组内先前试次的真实标签，再从剩余类别中均匀猜测，理论准确率为 {oracle*100:.2f}%。EEG 解码器无法获取这些真实标签。已分段的数据也缺少连续光标时钟和轨迹。",
        ),
        "n_participants": n,
        "feedback_test_trials": data["feedback_test_trials"],
        "source_objects": data["objects"],
        "schedule_check": {
            "n_participants": n,
            "complete_four_trial_groups": quartets,
            "theoretical_expected_accuracy_pct_with_prior_true_labels": 100 * oracle,
        },
        "groups": [
            title(
                "Training day · same feedback trials",
                "训练日期 · 相同反馈试次",
                primary,
                "Day-one calibration minus day-two calibration, paired within each person. A positive change favors training on day one.",
                "每人先计算第 1 日校准减第 2 日校准的差值。正值表示第 1 日训练更高。",
            ),
            title(
                "Calibration and feedback results",
                "校准与反馈的各项结果",
                levels,
                "Four-class balanced accuracy, with equal weight for each participant. Chance is 25%.",
                "四分类平衡准确率，各人等权，机会水平为 25%。",
            ),
            title(
                "Timing, electrodes and label controls",
                "时序、电极与标签对照",
                controls,
                "Compare motor and occipital features before and after the cue, the training prior, file position and shuffled training labels.",
                "比较提示前后运动区与枕区特征、训练类别先验、文件位置及打乱训练标签的对照。",
            ),
            title(
                "Paired decoder contrasts",
                "解码器之间的配对差",
                diffs,
                "All comparisons here hold the training and test conditions fixed.",
                "各行均固定训练和测试条件，再比较解码器。",
            ),
        ],
        "references": [
            ref(
                "Wang et al. · MI4 source archive (ODC-By)",
                "Wang 等 · MI4 原档案（ODC-By）",
                "https://huggingface.co/datasets/Jiaheng-Wang/ZJU-MI-EEG/tree/e60d6a740395cdedb18a621b8457aaf29f54037c/MI4",
            ),
            ref("Wang et al. · data paper", "Wang 等 · 数据论文", "https://doi.org/10.1109/TNSRE.2025.3591254"),
            ref("EEGNet", "EEGNet", "https://doi.org/10.1088/1741-2552/aace8c"),
            ref("TCFormer", "TCFormer", "https://doi.org/10.1038/s41598-025-16219-7"),
        ],
    }


def build_exports():
    inputs, checks, extraction, manifest, manifest_hash = read_inputs()
    document = {
        "schema_version": "bci-report-paired-eeg-studies-v1",
        "release_id": RELEASE,
        "release_date": manifest["release_date"],
        "manifest_sha256": manifest_hash,
        "input_sha256": manifest["input_sha256"],
        "studies": [
            pursue(
                inputs["pursue"],
                checks["pursue"],
                checks["pursue_threshold"],
                checks["equal_prior"],
                checks["prior_replay"],
            ),
            ke(inputs["ke"], extraction),
            wang(inputs["wang"], checks["wang"]),
        ],
    }
    words = {}

    def localize(value):
        if isinstance(value, list):
            return [localize(v) for v in value]
        if isinstance(value, dict):
            if set(value) == {"en", "zh"}:
                en, zh = value["en"], value["zh"]
                if words.setdefault(en, zh) != zh:
                    raise ValueError(f"Conflicting translation for {en!r}")
                return en
            return {k: localize(v) for k, v in value.items()}
        return value

    result = localize(document)
    validate_public(result)
    assert_valid_cohorts(result, require_explicit_subanalysis_count=True)
    return result, words


def serialized_export():
    return serialize(build_exports()[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result, words = build_exports()
    raw = serialize(result)
    out = {**dict.fromkeys(OUTPUTS, raw), TRANSLATIONS: serialize(words)}
    for path, value in out.items():
        if args.check:
            if path.read_bytes() != value:
                raise SystemExit("Stale export: " + str(path.relative_to(ROOT)))
        else:
            path.write_bytes(value)
    print(FILENAME, hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
