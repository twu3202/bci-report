# BCI Report Protocol Audit

Review an offline EEG protocol from its saved trial manifest, replay trace and
predictions. The tool runs with Python 3.9 or later and the standard library.
Decoder implementations supply their own signal access and model dependencies. Audit and comparison
outputs contain aggregate counts, declared protocol fields and input hashes.
The schedule output contains trial IDs for local replay.

## Quick start

From the repository root:

```bash
python3 -m pipeline.protocol_audit audit pipeline/protocol_audit/examples/protocol.json
python3 -m pipeline.protocol_audit schedule pipeline/protocol_audit/examples/protocol.json --order onset
python3 -m pipeline.protocol_audit schedule pipeline/protocol_audit/examples/protocol.json --schedule pipeline/protocol_audit/examples/explicit-schedule.json
python3 -m pipeline.protocol_audit compare pipeline/protocol_audit/examples/protocol.json pipeline/protocol_audit/examples/compare.json
```

The synthetic example includes a deliberate read beyond the decision sample.
Use `--fail-on-lookahead` to return exit code 2 on that audit finding. Malformed
inputs return 1. Unknown read stops are counted separately.

## Represent one protocol

The manifest lists windows in storage order and uses the schema identifier
`bci-report.protocol/v1`. Give each trial a stable ID and a participant ID.
Repeating recording IDs across participants is supported. Specify each window's
start, exclusive stop, and the first sample unavailable at decision time.
The same coordinate system applies within a recording. Negative sample
positions may represent a baseline relative to an event. Use
`read_stop_sample` for the exclusive upper bound of actual input access,
including data used to compute preprocessing statistics. Omit it or use null
when the upper bound is unknown. Include labels if you plan to compare scores.
Add `sampling_hz` to also report visibility in seconds, and optionally a
versioned `source_url` and `source_sha256` mapping to carry the declared source
artifacts in every report. Set `protocol_version` to the generating protocol's
version. The CLI records the tool version and computes the SHA-256 of every
input file it reads.

- Use `clock: source` for source timing, `waveform_verified` for demonstrated
  within-block waveform order, `derived` for generated coordinates, or
  `unknown` when evidence is absent. Onset sorting applies within recordings.
  Recording order follows first appearance and does not establish an original
  timeline across files.
- Declare when to reset state using `reset_at: participant`, `recording`, or
  `unknown`. The schedule assumes separate state per participant. Recording
  reset mode resets again whenever that participant enters a different
  recording, including when returning after a switch.
- Declare `update_order: predict_then_update`, `update_then_predict`, `frozen`,
  or `unknown`. With an instrumented list of observed steps, run
  `audit --trace TRACE.json` and use `--trace-order` and `--seed` to select the
  reference replay. Each trace entry contains `id`, `reset_before` (a boolean),
  and `operations` (an ordered list of `predict` and `update` calls). If each
  entry also contains `prediction`, verify it against an exact-ID map with
  `--predictions PREDICTIONS.json`. A trace discrepancy returns exit code 2.
  Instrument the decoder calls to obtain the trace.
- Generate the `full_shuffle` and `within_block_shuffle` schedules with the
  same seed. The block-preserving arm uses exactly the same relative order
  inside each recording as the complete shuffle. A shuffle is a sensitivity
  control, and its clock and state settings travel with the schedule.

## Use an external schedule

The [example](examples/explicit-schedule.json) uses the
`bci-report.replay-schedule/v1` schema. List every manifest window ID once in
`steps`, with a boolean `reset_before` per step. The first window for each
participant must reset. Later windows may reset at any boundary, including
within a recording. State is separate per participant, including when
participants interleave. With `audit --schedule SCHEDULE.json`, the supplied
resets apply to the audited trace. Without `--schedule`, the named built-in
order and declared reset scope apply as before.

Declare the basis of window inclusion and source manifest order with
`inclusion_basis` and `order_basis`. For default resets use the manifest's
`reset_basis`, and for explicit resets use the schedule's `reset_basis`.
An external schedule also accepts `basis` for its order and `schedule_version`
for the generating procedure. Use `label_derived` whenever the corresponding
decision uses ground-truth labels, including grouping windows by annotation or
resetting at gaps created by dropping unscored windows. Other accepted values
are `timestamp`, `metadata`, `stored`, `random`, and `unknown`. The built-in
onset order sorts by timestamp within a recording and the two shuffles use a
random order. The manifest inclusion and source order declarations remain in
the report so they can be inspected alongside the schedule's own basis.

Set `input_sha256.protocol` in a schedule to bind it to the original manifest
file. This is automatic for CLI-generated schedules. `schedule_sha256` is
computed over the emitted schedule excluding itself and `input_sha256` using
sorted JSON keys, compact separators and ASCII JSON escapes. The tool validates
the checksum when reading a schedule carrying one. The input file's raw
SHA-256 is reported separately under `input_sha256.replay_schedule`.

## Run a decoder and test invariance

`run_replay(protocol, make_decoder, order)` executes the declared reset and
operations. Alternatively pass `schedule=load_schedule(...)` in place of the
order. The decoder factory is called on resets. It and the decoder's `predict`
and `update` methods receive a `DecoderWindow`, containing the ID and sample
coordinates without the label. Return an integer or string class from
`predict`. `run_replay` returns the prediction map and operation trace.
Keep IDs label-free and let the factory and decoder close over only permitted
input data. To verify separation, repeat the fixed-schedule run with changed
scoring labels and compare each prediction by ID. The fixed-schedule check
holds the chosen windows and resets constant, so document their bases separately.

For a frozen decoder evaluated under two replay schedules, run
`frozen-check PROTOCOL.json FIRST.json SECOND.json` on their exact-ID prediction
maps. The check reports any changed IDs and returns exit code 2 on a mismatch.

The Python function `probe_prefix` tests output dependence on supplied
post-decision values. Use a fresh or identical decoder state for both passes.
For NumPy arrays with time first, pass `equal=numpy.array_equal` or a numerical
predicate with an explicit tolerance. A passing probe covers the particular
perturbation and output tested. The manifest audit checks the declared range
of input access.

## Compare fixed trials

Provide each arm as one predicted class per window. The tool requires the
same complete trial-ID set across arms and uses the manifest's ground truth.
For a replay that carries physically available unscored windows through the
decoder, set their labels to null and pass `--score-labeled-only`. Predictions
are still required for every window. Scores and participant resampling cover
the labeled subset, with scored window and participant counts reported separately.
Each participant contributes one balanced accuracy, averaging recall across
their observed classes. Accuracy is reported in percent. For a paired
difference, set the arm weights to `+1` and `-1`. A four-arm interaction such
as `(eight_long - four_long) - (eight_short - four_short)` uses four weights.
Intervals resample participants with the predictions held fixed and use a
shared draw across contrasts. They are pointwise and conditional on the fits.
Keep arm-specific visibility and state manifests when those settings differ.

## BCI Report validation

The included examples build a complete audit, schedule, and paired comparison
without EEG files. To run the accompanying tests:

```bash
python3 -m unittest discover -s pipeline/tests -p test_protocol_audit.py
```

The research adapters exercise the tool with prepared inputs. The BETA filter
probe covers the project filter applied to author-preprocessed epochs. The STEW
demonstration checks one matched schedule. The scoring analysis uses its own
permutations and bootstrap draws, recorded with the corresponding results.
