<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/public/logo-dark.svg">
  <img src="site/public/logo.svg" alt="BCI Report logo: a head seen from above with five electrode sites" width="96">
</picture>

# BCI Report

**Every EEG decoding score, reported with the protocol that produced it.**

[![Website](https://img.shields.io/badge/site-bci.report-b3450e)](https://bci.report)
[![Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20dataset-Twu31%2Fbci--report-yellow)](https://huggingface.co/datasets/Twu31/bci-report)
[![Results licence](https://img.shields.io/badge/results-CC%20BY%204.0-blue)](LICENSE-DATA)
[![Code licence](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23123296.svg)](https://doi.org/10.5281/zenodo.23123296)

[Website](https://bci.report) · [Explore](https://bci.report/explore/) · [Start here](https://bci.report/start/) · [Glossary](https://bci.report/glossary/) · [中文](https://bci.report/zh/) · [Dataset](https://huggingface.co/datasets/Twu31/bci-report) · [Data use & privacy](https://bci.report/data-use/)

</div>

---

A benchmark is only readable with its conditions. BCI Report publishes EEG
decoding results together with the cohort, electrode count, evaluation mode,
chance level, training budget and known limitations that produced each number —
and refuses to collapse them into one ranking, because the protocols do not
share a scale.

The homepage shows the November 6, 2026 core matrix, with 69 results across
14 methods and eight protocols from seven public datasets. The November 22
supplement reports results for all 17 method–protocol pairs left unrun in that
snapshot, bringing coverage to 86 pairs with results, 26 inapplicable and 0
unrun. Each pair counts one method on one protocol. In the supplement, the E1,
E8 and E9 sleep runs used six channels from 20 participants, and the semantic
target runs used 30 channels from 30 participants. The download labels sleep
as 19 participants and 17 channels and semantic targets as 26 channels. Its
BETA rows also say five folds. Those runs used seven participant-disjoint folds.
[Browse the matrix](https://bci.report/#overview) ·
[Download the supplement](https://bci.report/data/core-matrix-20261122.json)

Further evaluations include cross-subject Group eTRCA and TDCA on BETA,
three-seed means for core compact networks, six modern supervised architectures
from `braindecode 2.0.0`, and frozen EEG foundation encoders including
PhysioWave-T and the four-size ST-EEGFormer ladder. The pretraining exposure map
covers 17 selected checkpoints and links to disclosures for further checkpoints.
Around the matrix, thirty
bilingual questions each read their own reviewed export: cross-dataset &
cross-device zero-shot transfer, causal online de-identification & state
erasure, test-time electrode failure & spherical-spline recovery, readout
pooling & fine-tuning on zero-overlap PRATIBHA-2, deployment conditions,
within-family model scaling ladders, neural-vs-artifact shortcut audits, causal
online adaptation & state erasure, three-cohort auditory attention (n=82),
participant-level non-responder shares, causal online streaming & INT8
quantization, code-modulated VEP (`Thielen2021`, n=30), pretraining exposure
provenance, clinical groups, foundation models as frozen probes and adapted,
when a decoder should not act, questions asked in words, data quality checked
end to end, measurements beyond scalp EEG (including simultaneous EEG+fNIRS+ECG,
sEEG, and FALCON H2 drift) and small pilots. They are kept apart rather than summed, because they
measure different things. Research results, not diagnosis. No raw EEG, no
per-participant scores, no model weights.

## Get the data

```python
from datasets import load_dataset

load_dataset("Twu31/bci-report", "results")            # the core matrix as first released
load_dataset("Twu31/bci-report", "core_matrix_rows")   # rows that entered the core matrix later
load_dataset("Twu31/bci-report", "register")           # the open register's dataset ladder
```

Other configurations — topics, contrasts, seed_sensitivity, foundation_models,
eegpt_core, core_matrix_contrasts — are listed on the dataset card.

Or straight from the site, no account:

```bash
curl -O https://bci.report/data/experiments.json   # the core matrix as first released, with the directories
curl -s https://bci.report/api/index.md            # every download, what it holds and the release that ships it
```

What each file holds, loading examples and how to cite a release:
[bci.report/api](https://bci.report/api/).

## What is measured

| Protocol | Dataset | Cohort | Chance |
|---|---|---:|---:|
| Motor imagery vs. rest | ds003810 | 10 | 50% |
| SSVEP, 4 and 8 electrodes | BETA | 70 | 2.5% |
| P300 target | ds006593 | 21 | 50% |
| Semantic target | TMNRED | 30 | 50% |
| Mental arithmetic | EEGMAT | 36 | 50% |
| Sleep staging | EESM19 | 20 | 20% |
| Idle false activation | ds005342 | 4 | — |

Thirty questions sit alongside, each with its own protocol:
[cross-dataset & cross-device transfer](https://bci.report/topics/cross-dataset-transfer/) ·
[causal online de-identification & privacy](https://bci.report/topics/identity-and-privacy/) ·
[test-time electrode failure](https://bci.report/topics/electrode-failure/) ·
[readout pooling & fine-tuning](https://bci.report/topics/readout-and-finetuning/) ·
[dry vs. wet electrodes](https://bci.report/topics/dry-vs-wet/) ·
[screen to VR](https://bci.report/topics/screen-to-vr/) ·
[fewer electrodes](https://bci.report/topics/fewer-electrodes/) ·
[clinical groups](https://bci.report/topics/clinical-groups/) ·
[standing, walking, running](https://bci.report/topics/on-the-move/) ·
[an earlier session to a later one](https://bci.report/topics/later-sessions/) ·
[what calibration buys](https://bci.report/topics/calibration-budget/) ·
[which part of a pretrained model to update](https://bci.report/topics/model-adaptation/) ·
[model scaling ladders](https://bci.report/topics/model-scaling/) ·
[online adaptation & state erasure](https://bci.report/topics/online-adaptation/) ·
[when not to act](https://bci.report/topics/when-not-to-act/) ·
[neural signal or artifact](https://bci.report/topics/neural-or-artifact/) ·
[who does not respond](https://bci.report/topics/who-does-not-respond/) ·
[online streaming & CPU latency](https://bci.report/topics/online-streaming/) ·
[sleep-stage balance](https://bci.report/topics/sleep-staging/) ·
[does pretraining help](https://bci.report/topics/does-pretraining-help/) ·
[pretraining exposure map](https://bci.report/topics/pretraining-exposure/) ·
[one model, several questions](https://bci.report/topics/shared-encoder/) ·
[questions asked in words](https://bci.report/topics/questions-in-language/) ·
[SSVEP frequencies a decoder never trained on](https://bci.report/topics/new-ssvep-frequencies/) ·
[code-modulated VEP](https://bci.report/topics/code-modulated-vep/) ·
[auditory attention across hearing cohorts](https://bci.report/topics/auditory-attention/) ·
[what the files show when checked end to end](https://bci.report/topics/data-quality/) ·
[beyond scalp EEG](https://bci.report/topics/beyond-scalp-eeg/) ·
[synchronized EEG and ECG](https://bci.report/topics/eeg-ecg-fusion/) ·
[what a small pilot can show](https://bci.report/topics/pilot-studies/)

Every dataset and every method also has its own page, gathering each figure
measured on it wherever it appears on the site:
[datasets](https://bci.report/datasets/) (BETA, EESM19, the wearable dry/wet
SSVEP set, the Mobile BCI set, …) ·
[methods](https://bci.report/methods/) (EEGNet, LaBraM, CBraMod, EEGPT, CCA,
FBCCA, eTRCA, …, plus the cross-protocol [frozen foundation-encoder overview](https://bci.report/methods/#foundation)).
So does each core-matrix protocol:
[protocols](https://bci.report/protocols/) gives each one its cohort, split,
electrodes, window, training mode, chance level, every method's score, and an
inline pick-two comparator. To inspect how methods separate across protocols
without collapsing them into an overall score, [explore](https://bci.report/explore/)
provides a level-removed 2D method profile map, a free protocol-by-protocol
interval scatter, a 7×7 Spearman agreement matrix, and a paired pick-two
comparator; [start here](https://bci.report/start/) and the
[glossary](https://bci.report/glossary/) introduce EEG paradigms, chance levels,
and descriptive intervals for new readers. Those pages add no number of their
own; the site's checks re-read every figure on them from the download it came
from.

For assistants and agents: [llms.txt](https://bci.report/llms.txt) indexes every
page with its short answer, [llms-full.txt](https://bci.report/llms-full.txt)
holds every English page in one file, and every page has a Markdown copy at
`<page>/index.md`.

### Jev-style evaluation

"Jev-style" here means the interface of a decision model like
[TypeSafe's Jev](https://typesafe.ai/blog/introducing-system-one-models-and-jev),
applied to EEG: encode the recording once, then answer several explicit, typed
questions about it, each with a probability. The research plan started from a
vision paper that applies the same idea to images: Yu & Yao, 2026 · Visual Jev:
Accurate and Efficient Decisions from Shared Visual Context
([arXiv:2609.25845](https://arxiv.org/abs/2609.25845)).

The plan, set out on [when not to act](https://bci.report/topics/when-not-to-act/#decision-research),
asks whether this holds up on EEG in three routes, all run on public data, and
[Jev-style questions on EEG: the evidence](https://bci.report/jev-style/) gathers them:
[reliable decisions](https://bci.report/topics/when-not-to-act/#reliable-decisions) ·
[one model, several questions](https://bci.report/topics/shared-encoder/) ·
[questions in language](https://bci.report/topics/questions-in-language/), mostly a
negative result for questions the EEG head was never trained on.

What the newest releases changed, one line for every earlier release, and a
dated register of what was held back: [bci.report/releases](https://bci.report/releases/).
Every reviewed release as released, each download with its SHA-256:
[bci.report/releases/archive](https://bci.report/releases/archive/).

## Read this before ranking anything

- **Chance level differs per protocol.** 57% on 40-class SSVEP is far above
  chance; 57% on a binary task is barely above it. Sorting across protocols
  compares numbers that do not share a scale.
- **Intervals are descriptive.** Bootstrap spreads over the scoring set, not
  confidence intervals, and not a basis for significance claims.
- **Most comparisons use one seed.** Two protocols add a three-seed check.
- **Electrode subsets are not headsets.** A 4-channel subset of a lab recording
  does not validate a 4-channel device.
- **A small cohort is close to its parts.** The idle protocol has four people,
  and its published mean can be turned back into a count. The arithmetic is
  [written out on the site](https://bci.report/data-use/#small-cohorts) rather
  than left for a reader to discover.

## How it is built

Private sources → fixed local experiments → independent audits → source and
model release decisions → reviewed export → `site/dist/` → host.

Raw EEG, trial rows, participant identifiers, embeddings, trained heads and
pretrained weights never cross the export boundary. Every published number is
reproduced from pinned inputs and checked against a review audit before it can
ship; the Hugging Face mirror is built from the same bytes the site serves, so
there is no second export path.

```bash
cd site && npm run build && node scripts/check-workbench.mjs
.venv/bin/python -m unittest discover -s pipeline/publication -p 'test_*.py'
.venv/bin/python -m unittest discover -s pipeline/tests -p 'test_*.py'
.venv/bin/python pipeline/publication/check_site_artifact.py
```

Passing these is not proof of anonymity. They match known-bad shapes and cannot
reason about reconstruction from small denominators — which is why the idle
cohort's invertibility is disclosed rather than asserted away.

| Path | What it is |
|---|---|
| `site/` | The Astro site. Zero framework JS; the coverage matrix is server-rendered. |
| `pipeline/publication/` | The release boundary: reviewed export, artifact inspection, dataset mirror. |
| `pipeline/` | Literature catalogue, verified-result store, news ingestion with a manual gate. |
| `data/` | Hand-maintained catalogues of models, benchmarks and verified results. |
| `research/` | Rights and privacy review evidence, per dataset. |

## Corrections

Scientific corrections, benchmark-method questions, and rights, privacy or
attribution concerns are welcome — **including ones that would withdraw a
published result.** Affected results can be withheld while an issue is reviewed.

Open an issue, or write to <contact@bci.report> for scientific corrections and
<privacy@bci.report> for rights, privacy and withdrawal requests. Please do not
send raw EEG, participant names or health records.

## Credit and licence

Results were computed from public datasets released by other researchers. Credit
belongs to them; this project adds only the measurements. Every published row
carries its own source, licence and attribution.

| What | Licence |
|---|---|
| Aggregate results: the result tables and protocol descriptors in `site/public/data/`, served under `bci.report/data/` (see the [data API](https://bci.report/api/)) and mirrored on Hugging Face | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — see [LICENSE-DATA](LICENSE-DATA) |
| Code: the site, the publication pipeline and their scripts | [MIT](LICENSE) |
| Self-hosted web fonts (`Newsreader`, `Inter`, `IBM Plex Mono` in `site/public/fonts/`) | [SIL OFL 1.1](https://openfontlicense.org/) |
| The EEG recordings the results were computed from | Their authors' own terms. Not in this repository; each [dataset page](https://bci.report/datasets/) names the source and its licence |

CC BY 4.0 covers the measurements this project produced — it does not and
cannot relicense the underlying recordings, which keep their own terms.

To cite a release, use [CITATION.cff](CITATION.cff) (GitHub's "Cite this
repository"), and cite the upstream dataset each figure was computed on — every
[dataset page](https://bci.report/datasets/) gives its credit line. Every topic,
dataset and method page also ends with a "Cite this page" block naming the
releases its figures come from. New releases appear in the
[Atom feed](https://bci.report/releases.xml).

Every GitHub release is archived on Zenodo with its own version DOI; the
concept DOI [10.5281/zenodo.23123296](https://doi.org/10.5281/zenodo.23123296)
always resolves to the newest one, and is the one to cite. `.zenodo.json`
describes the repository for that archive; it is written by
`site/scripts/write-zenodo-metadata.mjs` from `CITATION.cff` and the built
dataset pages, and the site checks hold it to them.

> **Known limits.** Most core-matrix cells come from one seed, the smallest
> cohort is four people, and catalogued models without a score are listed as
> such in the model directory. Each page states its own limits next to its
> numbers.
