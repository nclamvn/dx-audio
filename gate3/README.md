# Gate V3.0 · Forecast an MP3 archive before writing it

This branch adds a local forecast tool for the **frozen DXV2 encoder**. The V1 and V2 source manifests are unchanged. No V3 codec is shipped here. A predicted archive size is specific to the selected encoder. It cannot tell you the shortest description of a particular file under every possible coding system.

## Chạy dự đoán

Dùng Python 3, Bash và trình biên dịch C++17. Chạy từ gốc kho mã. Lần đầu công cụ tự biên dịch. Chỉ dùng MP3 MPEG-1 Layer III tin cậy. Dữ liệu được xử lý tại máy, không tải lên dịch vụ nào. Tệp gốc và thẻ được giữ nguyên. Không ghi tệp nén.

```bash
python3 gate3/estimate.py input.mp3 --bytes 3500000
python3 gate3/estimate.py input.mp3 --save 35 --mode fast
python3 gate3/estimate.py input.mp3 --save 40 --mode score
python3 gate3/probe.py input.mp3 --mode score
```

- **fast** đọc toàn bộ tệp, chấm điểm đầy đủ phần phụ và lấy mẫu khoảng 10% số khung để tính chi phí mô hình phổ. Phù hợp để sàng lọc. Khoảng tham khảo dựa trên sai số của mười bài cũ, không phải cam kết xác suất.
- **score** tính xác suất cho tất cả ký hiệu. Cách này tốn gần bằng chạy bộ nén, có ích khi cần dự toán dung lượng sát hơn mà không tạo luồng nén.
- **auto** mặc định dùng fast và chuyển sang score khi ngưỡng yêu cầu nằm trong khoảng chưa chắc chắn. Hai thành phần được kiểm tra riêng. Chính sách chuyển chế độ là một tiện ích bổ sung.

## What the two estimates mean

The probe is generated from the hash-checked V2 tree in an isolated build directory. It parses the MP3, reads its original Huffman codes, tracks reservoir and recovery information, and counts the fixed bytes. Both prediction paths skip output headers, skip the arithmetic coding update entirely and exit before the arithmetic writer finalizes. They require zero emitted bits and zero stdout bytes from the native probe. No V2 archive, input-specific result lookup, decoder run or round-trip test is used in prediction. Use the actual codec and compare the recovered bytes before relying on an archive.

**Fast.** Take a deterministic contiguous window of 12 frames in each block of 120 frames, with proportional rounding for the final partial block. Advance the inexpensive rolling match dictionary on skipped frames. Score all side streams. Scale sampled spectral self-information by the ratio of total to sampled source spectral bits. The sampled model does not have the full adaptive history. Subtract the median signed size error fitted on the ten previous CC0 tracks. Report a symmetric radius equal to their largest absolute corrected residual plus 0.001 percentage point. This deliberately simple range is neither a confidence interval nor a mathematical bound. Periodic arrangements, changes of instrumentation, unusual stereo, short files, unsupported MPEG versions and new encoders can invalidate the estimate.

**Score.** For each event i, V2 gives a probability fᵢ/sᵢ with integer frequency fᵢ and scale sᵢ, including escape events. The ideal length is I = Σ log₂(sᵢ/fᵢ). This is cross-entropy under a particular adaptive model. It is neither the source entropy nor a lower bound on file size.

A conservative size allowance follows from the 31-bit range coder. Let Wᵢ be its inclusive width after renormalization, W₀ = 2³¹ and Q = 2²⁹. The two renormalization loops leave the interval straddling the midpoint and reaching outside the central half, so Q ≤ Wᵢ ≤ W₀. For rᵢ rescalings, Wᵢ = 2^rᵢ fᵢ floor(Wᵢ₋₁/sᵢ). Telescoping gives

    Σ rᵢ = I + Σ[−log₂(1 − (Wᵢ₋₁ mod sᵢ)/Wᵢ₋₁)] + log₂(Wlast/W₀)
         ≤ I + E
    E    = Σ sᵢ / ((Q − max sᵢ) ln 2).

The inequality uses −ln(1−x) ≤ x/(1−x) and requires max sᵢ < Q. The emitted payload uses at most one bit per rescaling including deferred bits, two final bits and seven alignment bits. The implemented ceiling adds a further guard bit. It includes 76 wrapper bytes, 11 inner header bytes and any initial frame recovery data. The point estimate uses 0.20 E as a heuristic correction. Only the conservative formula has the upper-bound argument in real arithmetic. The code uses floating point and was checked empirically, not formally verified for arbitrary file lengths or damaged inputs.

An upper estimate below a budget supports feasibility for this codec. An upper estimate above the budget proves no impossibility. For lossless coding, changing the codebook or allowing shared knowledge changes the description length. A universal per-file optimum cannot be inferred from these measurements.

## Physical bit ledger and remaining opportunities

The audit path runs only after forecasts are sealed. It counts actual bit writes by active call site. A deferred arithmetic bit is charged to the event which emits it, including finalization. This convention gives exact totals and approximate attribution at symbol boundaries. Each instrumented inner stream must match ordinary V2 bit for bit.

- tags, side, scalefactors and bounds cover the non-spectral symbols. Side includes gain, block switches, stereo flags and region tables.
- magnitudes and small_values record coefficient magnitudes for big-value and count1 regions. signs and extensions separate sign bits and escape coefficient details.
- reservoir_aux includes stuffing, reservoir and ancillary payload. termination includes arithmetic finalization and byte padding. The three raw header and recovery entries are reported separately.

The optional shadow calculation tracks an online probability correction grouped by context, band, probability bin, match confidence and stereo mode. It uses only earlier residuals. Positive gain is the difference in ideal log losses in bits, not bytes saved on disk. Negative values are retained. It is one limited diagnostic for predictable residuals and cannot measure all potential improvements. There is no new bitstream format in this gate.

## Reproduction

Use the [protocol](PROTOCOL.md), [holdout manifest](holdout.json), [sealed predictions](forecasts.json) and [actual measurements](actuals.json). Run the first command for the archived tests. For fresh measurements provide the unmodified CC0 downloads locally as `inputs/<id>.mp3`. The two forecast modes finish for every file before the validation process starts. Do not replace the published evidence.

```bash
python3 gate3/report.py
python3 gate3/build.py
bash v2/make.sh
python3 gate3/forecast.py inputs trial.json
digest=$(python3 -c 'import hashlib; print(hashlib.sha256(open("trial.json","rb").read()).hexdigest())')
python3 gate3/validate.py inputs trial.json "$digest" measurements.json
```

Three workers process the files in descending size. Times exclude build, file loading and verification. They include process startup. Fast scans and ordinary encoding run in different phases on the same shared host. Treat the speed ratio as indicative, not a hardware benchmark. Prediction hashes include elapsed times and will differ between runs. Compare the byte forecasts and archived digests. Source and evidence are provided under the root license. No music is distributed in this branch.

See the [acceptance report](RESULTS.md) and [per-file results](results.csv). To audit fresh measurements without replacing any evidence use the same forecast and measurement files as above.

```bash
python3 gate3/report.py --predictions trial.json --digest "$digest" --actuals measurements.json
python3 -m unittest discover -s gate3
```
