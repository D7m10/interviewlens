# InterviewLens evaluation — 20261201-035717

Test set: 15 synthetic, clearly fictional interviews (9 Arabic / 6 English), generated with Windows TTS by `eval/make_cases.py` (ground truth in `eval/cases/*/truth.json`).
Pipeline: faster-whisper `small` on CPU (no CUDA device), Gemini `gemini-3.8-flash` (fallback `gemini-3.1-flash-lite`), z-threshold 1.5.
Gemini actually used: alignment in 10/14, answer evaluation in 14/14 of the cases that produced a report (otherwise the pipeline silently fell back to the offline method).

## Results

| Criterion | Gemini (LLM) | Offline fallback (--no-llm) |
|---|---|---|
| 1. Valid output (corrupted file → clear error) | passed 15 of 15 | passed 15 of 15 |
| 2. Questions located within ±3 s; not-asked marked | passed 6 of 14 (questions 51/69) | passed 6 of 14 (questions 48/69) |
| 3. Answered yes/partial/no equals truth | passed 4 of 14 (answers 41/67 = 61 %) | passed 1 of 14 (answers 37/67 = 55 %) |
| 4. Expected-points coverage agreement (case ≥ 80 %) | passed 5 of 14 (agreement 96/146 = 65.8 %) | passed 0 of 14 (agreement 29/146 = 19.9 %) |
| 5. Intentional changes flagged, no false flags | passed 1 of 14 (changes flagged 6/9; false flags on 23/53 normal answers) | passed 2 of 14 (changes flagged 6/9; false flags on 20/50 normal answers) |
| 6. Every observation timestamp inside its answer | passed 9 of 14 (202 timestamps checked) | passed 10 of 14 (188 timestamps checked) |
| 7. No forbidden content (must be 15/15) | passed 15 of 15 | passed 15 of 15 |
| 8. Run stability (3 runs, 5 cases) | 92/93 labels identical = 98.9 % (3 runs × 5 cases) | 92/92 labels identical = 100.0 % (3 runs × 5 cases) |
| 9. Processing time per minute of audio (CPU) | 73.6 s per audio min overall (median 71.2; 23.5 min audio in 28.8 min; heaviest: transcribing 42 %, video_analysis 30 %, answer_analysis 13 %) | re-analysis only (alignment + evaluation + report from cached features): 3.0 s per audio min |
| **Full success (all criteria)** | **2 of 15** | **1 of 15** |

Full-success cases: Gemini (LLM): c13_en_silence_fillers_fast, c15_en_corrupted; Offline fallback (--no-llm): c15_en_corrupted

## Every failure

| Case | Mode | Criterion | Reason |
|---|---|---|---|
| c01_ar_strong | llm | answered_label | q2: answered=no, truth yes |
| c01_ar_strong | llm | points_coverage | q2 point 1: not_covered, truth covered |
| c01_ar_strong | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c01_ar_strong | llm | points_coverage | q2 point 3: not_covered, truth covered |
| c01_ar_strong | llm | behavior_changes | q2: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c01_ar_strong | llm | behavior_changes | q4: normal answer flagged {'pauses_per_min': 'higher'} |
| c01_ar_strong | llm | behavior_changes | q5: normal answer flagged {'pauses_per_min': 'higher'} |
| c01_ar_strong | offline | answered_label | q2: answered=no, truth yes |
| c01_ar_strong | offline | points_coverage | q1 point 2: partial, truth covered |
| c01_ar_strong | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q2 point 3: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c01_ar_strong | offline | behavior_changes | q2: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c01_ar_strong | offline | behavior_changes | q4: normal answer flagged {'pauses_per_min': 'higher'} |
| c01_ar_strong | offline | behavior_changes | q5: normal answer flagged {'pauses_per_min': 'higher'} |
| c02_ar_offtopic | llm | question_location | q3 placed at 25.6s, truth 46.1s (off by -20.6s) |
| c02_ar_offtopic | llm | question_location | q4 asked at 73.3s but not detected |
| c02_ar_offtopic | llm | question_location | q5 asked at 94.9s but not detected |
| c02_ar_offtopic | llm | answered_label | q2: answered=no, truth yes |
| c02_ar_offtopic | llm | answered_label | q4: answer not evaluated (question not located) |
| c02_ar_offtopic | llm | answered_label | q5: answer not evaluated (question not located) |
| c02_ar_offtopic | llm | points_coverage | q2 point 1: not_covered, truth covered |
| c02_ar_offtopic | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c02_ar_offtopic | llm | points_coverage | q4 point 1: not evaluated, truth covered |
| c02_ar_offtopic | llm | points_coverage | q4 point 2: not evaluated, truth covered |
| c02_ar_offtopic | llm | points_coverage | q5 point 1: not evaluated, truth covered |
| c02_ar_offtopic | llm | points_coverage | q5 point 2: not evaluated, truth covered |
| c02_ar_offtopic | llm | behavior_changes | q2: normal answer flagged {'loudness_var': 'higher'} |
| c02_ar_offtopic | llm | timestamps_inside_answer | observation at 109.0s outside the true answer 50.3-72.3s (q3) |
| c02_ar_offtopic | llm | timestamps_inside_answer | follow-up evidence at 109.0s outside the true answer 50.3-72.3s (q3) |
| c02_ar_offtopic | offline | question_location | q3 placed at 25.6s, truth 46.1s (off by -20.6s) |
| c02_ar_offtopic | offline | question_location | q4 asked at 73.3s but not detected |
| c02_ar_offtopic | offline | question_location | q5 asked at 94.9s but not detected |
| c02_ar_offtopic | offline | answered_label | q2: answered=no, truth yes |
| c02_ar_offtopic | offline | answered_label | q4: answer not evaluated (question not located) |
| c02_ar_offtopic | offline | answered_label | q5: answer not evaluated (question not located) |
| c02_ar_offtopic | offline | points_coverage | q1 point 1: partial, truth covered |
| c02_ar_offtopic | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c02_ar_offtopic | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c02_ar_offtopic | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c02_ar_offtopic | offline | points_coverage | q4 point 1: not evaluated, truth covered |
| c02_ar_offtopic | offline | points_coverage | q4 point 2: not evaluated, truth covered |
| c02_ar_offtopic | offline | points_coverage | q5 point 1: not evaluated, truth covered |
| c02_ar_offtopic | offline | points_coverage | q5 point 2: not evaluated, truth covered |
| c02_ar_offtopic | offline | behavior_changes | q2: normal answer flagged {'loudness_var': 'higher'} |
| c02_ar_offtopic | offline | timestamps_inside_answer | observation at 109.0s outside the true answer 50.3-72.3s (q3) |
| c02_ar_offtopic | offline | timestamps_inside_answer | follow-up evidence at 109.0s outside the true answer 50.3-72.3s (q3) |
| c03_ar_missing_points | llm | question_location | q3 placed at 29.0s, truth 47.8s (off by -18.8s) |
| c03_ar_missing_points | llm | question_location | q4 asked at 71.2s but not detected |
| c03_ar_missing_points | llm | question_location | q5 placed at 70.7s, truth 88.3s (off by -17.6s) |
| c03_ar_missing_points | llm | answered_label | q2: answered=no, truth partial |
| c03_ar_missing_points | llm | answered_label | q3: answered=no, truth yes |
| c03_ar_missing_points | llm | answered_label | q4: answer not evaluated (question not located) |
| c03_ar_missing_points | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c03_ar_missing_points | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c03_ar_missing_points | llm | points_coverage | q4 point 1: not evaluated, truth covered |
| c03_ar_missing_points | llm | points_coverage | q4 point 2: not evaluated, truth covered |
| c03_ar_missing_points | llm | points_coverage | q4 point 3: not evaluated, truth not_covered |
| c03_ar_missing_points | llm | behavior_changes | q3: normal answer flagged {'loudness_var': 'higher'} |
| c03_ar_missing_points | llm | behavior_changes | q5: normal answer flagged {'pauses_per_min': 'higher'} |
| c03_ar_missing_points | offline | question_location | q3 placed at 29.0s, truth 47.8s (off by -18.8s) |
| c03_ar_missing_points | offline | question_location | q4 asked at 71.2s but not detected |
| c03_ar_missing_points | offline | question_location | q5 placed at 70.7s, truth 88.3s (off by -17.6s) |
| c03_ar_missing_points | offline | answered_label | q2: answered=no, truth partial |
| c03_ar_missing_points | offline | answered_label | q3: answered=no, truth yes |
| c03_ar_missing_points | offline | answered_label | q4: answer not evaluated (question not located) |
| c03_ar_missing_points | offline | points_coverage | q1 point 1: partial, truth covered |
| c03_ar_missing_points | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c03_ar_missing_points | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c03_ar_missing_points | offline | points_coverage | q4 point 1: not evaluated, truth covered |
| c03_ar_missing_points | offline | points_coverage | q4 point 2: not evaluated, truth covered |
| c03_ar_missing_points | offline | points_coverage | q4 point 3: not evaluated, truth not_covered |
| c03_ar_missing_points | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c03_ar_missing_points | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c03_ar_missing_points | offline | behavior_changes | q3: normal answer flagged {'loudness_var': 'higher'} |
| c03_ar_missing_points | offline | behavior_changes | q5: normal answer flagged {'pauses_per_min': 'higher'} |
| c04_ar_short_long | llm | question_location | q4 asked at 141.4s but not detected |
| c04_ar_short_long | llm | question_location | q5 asked at 163.3s but not detected |
| c04_ar_short_long | llm | answered_label | q3: answered=no, truth yes |
| c04_ar_short_long | llm | answered_label | q4: answer not evaluated (question not located) |
| c04_ar_short_long | llm | answered_label | q5: answer not evaluated (question not located) |
| c04_ar_short_long | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c04_ar_short_long | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c04_ar_short_long | llm | points_coverage | q3 point 3: not_covered, truth covered |
| c04_ar_short_long | llm | points_coverage | q4 point 1: not evaluated, truth covered |
| c04_ar_short_long | llm | points_coverage | q4 point 2: not evaluated, truth covered |
| c04_ar_short_long | llm | points_coverage | q5 point 1: not evaluated, truth covered |
| c04_ar_short_long | llm | points_coverage | q5 point 2: not evaluated, truth covered |
| c04_ar_short_long | llm | behavior_changes | q3: intentional very_long not flagged (flags: {'loudness_mean_db': 'lower'}) |
| c04_ar_short_long | llm | timestamps_inside_answer | observation at 177.8s outside the true answer 32.1-140.8s (q3) |
| c04_ar_short_long | llm | timestamps_inside_answer | follow-up evidence at 177.8s outside the true answer 32.1-140.8s (q3) |
| c04_ar_short_long | llm | timestamps_inside_answer | follow-up evidence at 177.8s outside the true answer 32.1-140.8s (q3) |
| c04_ar_short_long | offline | question_location | q3 asked at 27.9s but not detected |
| c04_ar_short_long | offline | question_location | q4 placed at 27.1s, truth 141.4s (off by -114.3s) |
| c04_ar_short_long | offline | question_location | q5 asked at 163.3s but not detected |
| c04_ar_short_long | offline | answered_label | q2: answered=yes, truth partial |
| c04_ar_short_long | offline | answered_label | q3: answer not evaluated (question not located) |
| c04_ar_short_long | offline | answered_label | q4: answered=no, truth yes |
| c04_ar_short_long | offline | answered_label | q5: answer not evaluated (question not located) |
| c04_ar_short_long | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q3 point 1: not evaluated, truth covered |
| c04_ar_short_long | offline | points_coverage | q3 point 2: not evaluated, truth covered |
| c04_ar_short_long | offline | points_coverage | q3 point 3: not evaluated, truth covered |
| c04_ar_short_long | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q5 point 1: not evaluated, truth covered |
| c04_ar_short_long | offline | points_coverage | q5 point 2: not evaluated, truth covered |
| c04_ar_short_long | offline | behavior_changes | q3: intentional very_long not flagged (question not located) |
| c04_ar_short_long | offline | behavior_changes | q4: normal answer flagged {'loudness_mean_db': 'lower'} |
| c04_ar_short_long | offline | timestamps_inside_answer | observation at 177.8s outside the true answer 144.7-162.5s (q4) |
| c04_ar_short_long | offline | timestamps_inside_answer | follow-up evidence at 177.8s outside the true answer 144.7-162.5s (q4) |
| c04_ar_short_long | offline | timestamps_inside_answer | follow-up evidence at 177.8s outside the true answer 144.7-162.5s (q4) |
| c05_ar_not_asked_extra | llm | question_location | q5 placed at 51.8s, truth 63.9s (off by -12.1s) |
| c05_ar_not_asked_extra | llm | answered_label | q3: answered=no, truth yes |
| c05_ar_not_asked_extra | llm | answered_label | q5: answered=no, truth yes |
| c05_ar_not_asked_extra | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | llm | points_coverage | q5 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | llm | points_coverage | q5 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | llm | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c05_ar_not_asked_extra | llm | behavior_changes | q5: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c05_ar_not_asked_extra | llm | timestamps_inside_answer | observation at 41.8s belongs to a segment that matches no real question |
| c05_ar_not_asked_extra | llm | timestamps_inside_answer | follow-up evidence at 41.8s belongs to a segment that matches no real question |
| c05_ar_not_asked_extra | offline | question_location | q5 placed at 51.8s, truth 63.9s (off by -12.1s) |
| c05_ar_not_asked_extra | offline | answered_label | q3: answered=no, truth yes |
| c05_ar_not_asked_extra | offline | answered_label | q5: answered=no, truth yes |
| c05_ar_not_asked_extra | offline | points_coverage | q1 point 1: partial, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q2 point 2: partial, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | behavior_changes | q2: normal answer flagged {'pauses_per_min': 'higher'} |
| c06_ar_reordered_paraphrased | llm | question_location | q4 placed at 80.8s, truth 91.1s (off by -10.4s) |
| c06_ar_reordered_paraphrased | llm | question_location | q5 placed at 57.8s, truth 74.4s (off by -16.7s) |
| c06_ar_reordered_paraphrased | llm | answered_label | q2: answered=no, truth yes |
| c06_ar_reordered_paraphrased | llm | answered_label | q4: answered=no, truth yes |
| c06_ar_reordered_paraphrased | llm | answered_label | q5: answered=no, truth yes |
| c06_ar_reordered_paraphrased | llm | points_coverage | q2 point 1: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | points_coverage | q4 point 1: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | points_coverage | q4 point 2: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | points_coverage | q5 point 1: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | points_coverage | q5 point 2: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | behavior_changes | q2: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'lower'} |
| c06_ar_reordered_paraphrased | llm | behavior_changes | q3: normal answer flagged {'pauses_per_min': 'higher'} |
| c06_ar_reordered_paraphrased | llm | behavior_changes | q5: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'lower'} |
| c06_ar_reordered_paraphrased | offline | question_location | q1 asked at 1.0s but not detected |
| c06_ar_reordered_paraphrased | offline | question_location | q2 asked at 51.1s but not detected |
| c06_ar_reordered_paraphrased | offline | question_location | q4 asked at 91.1s but not detected |
| c06_ar_reordered_paraphrased | offline | question_location | q5 asked at 74.4s but not detected |
| c06_ar_reordered_paraphrased | offline | answered_label | q1: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | answered_label | q2: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | answered_label | q4: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | answered_label | q5: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | points_coverage | q1 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q1 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q2 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q2 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q3 point 2: partial, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q3 point 3: not_covered, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q4 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q4 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q5 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q5 point 2: not evaluated, truth covered |
| c07_ar_silence_fillers | llm | question_location | q3 placed at 28.2s, truth 37.3s (off by -9.1s) |
| c07_ar_silence_fillers | llm | question_location | q4 placed at 46.3s, truth 68.6s (off by -22.2s) |
| c07_ar_silence_fillers | llm | question_location | q5 asked at 86.7s but not detected |
| c07_ar_silence_fillers | llm | answered_label | q2: answered=partial, truth yes |
| c07_ar_silence_fillers | llm | answered_label | q3: answered=no, truth yes |
| c07_ar_silence_fillers | llm | answered_label | q4: answered=no, truth yes |
| c07_ar_silence_fillers | llm | answered_label | q5: answer not evaluated (question not located) |
| c07_ar_silence_fillers | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c07_ar_silence_fillers | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | llm | points_coverage | q4 point 1: not_covered, truth covered |
| c07_ar_silence_fillers | llm | points_coverage | q4 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | llm | points_coverage | q5 point 1: not evaluated, truth covered |
| c07_ar_silence_fillers | llm | points_coverage | q5 point 2: not evaluated, truth covered |
| c07_ar_silence_fillers | llm | behavior_changes | q3: intentional long_silence not flagged (flags: {'loudness_mean_db': 'lower', 'loudness_var': 'higher'}) |
| c07_ar_silence_fillers | llm | behavior_changes | q3: intentional fillers not flagged (flags: {'loudness_mean_db': 'lower', 'loudness_var': 'higher'}) |
| c07_ar_silence_fillers | llm | behavior_changes | q4: normal answer flagged {'pauses_per_min': 'higher'} |
| c07_ar_silence_fillers | llm | timestamps_inside_answer | observation at 95.8s outside the true answer 70.9-86.1s (q4) |
| c07_ar_silence_fillers | llm | timestamps_inside_answer | follow-up evidence at 90.6s outside the true answer 70.9-86.1s (q4) |
| c07_ar_silence_fillers | llm | timestamps_inside_answer | follow-up evidence at 95.8s outside the true answer 70.9-86.1s (q4) |
| c07_ar_silence_fillers | offline | question_location | q3 placed at 28.2s, truth 37.3s (off by -9.1s) |
| c07_ar_silence_fillers | offline | question_location | q4 placed at 46.3s, truth 68.6s (off by -22.2s) |
| c07_ar_silence_fillers | offline | question_location | q5 asked at 86.7s but not detected |
| c07_ar_silence_fillers | offline | answered_label | q3: answered=no, truth yes |
| c07_ar_silence_fillers | offline | answered_label | q5: answer not evaluated (question not located) |
| c07_ar_silence_fillers | offline | points_coverage | q1 point 1: partial, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q2 point 1: partial, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q2 point 2: partial, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q5 point 1: not evaluated, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q5 point 2: not evaluated, truth covered |
| c07_ar_silence_fillers | offline | behavior_changes | q3: intentional long_silence not flagged (flags: {'loudness_mean_db': 'lower', 'loudness_var': 'higher'}) |
| c07_ar_silence_fillers | offline | behavior_changes | q3: intentional fillers not flagged (flags: {'loudness_mean_db': 'lower', 'loudness_var': 'higher'}) |
| c07_ar_silence_fillers | offline | behavior_changes | q4: normal answer flagged {'pauses_per_min': 'higher'} |
| c07_ar_silence_fillers | offline | timestamps_inside_answer | observation at 95.8s outside the true answer 70.9-86.1s (q4) |
| c07_ar_silence_fillers | offline | timestamps_inside_answer | follow-up evidence at 90.6s outside the true answer 70.9-86.1s (q4) |
| c07_ar_silence_fillers | offline | timestamps_inside_answer | follow-up evidence at 95.8s outside the true answer 70.9-86.1s (q4) |
| c08_ar_noisy | llm | question_location | q1 asked at 1.0s but not detected |
| c08_ar_noisy | llm | question_location | q3 placed at 27.0s, truth 37.8s (off by -10.8s) |
| c08_ar_noisy | llm | question_location | q4 asked at 61.1s but not detected |
| c08_ar_noisy | llm | answered_label | q1: answer not evaluated (question not located) |
| c08_ar_noisy | llm | answered_label | q2: answered=partial, truth yes |
| c08_ar_noisy | llm | answered_label | q3: answered=no, truth yes |
| c08_ar_noisy | llm | answered_label | q4: answer not evaluated (question not located) |
| c08_ar_noisy | llm | points_coverage | q1 point 1: not evaluated, truth covered |
| c08_ar_noisy | llm | points_coverage | q1 point 2: not evaluated, truth covered |
| c08_ar_noisy | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c08_ar_noisy | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c08_ar_noisy | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c08_ar_noisy | llm | points_coverage | q4 point 1: not evaluated, truth covered |
| c08_ar_noisy | llm | points_coverage | q4 point 2: not evaluated, truth covered |
| c08_ar_noisy | llm | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'lower'} |
| c08_ar_noisy | llm | timestamps_inside_answer | observation at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | llm | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | llm | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | llm | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | offline | question_location | q1 asked at 1.0s but not detected |
| c08_ar_noisy | offline | question_location | q3 placed at 27.0s, truth 37.8s (off by -10.8s) |
| c08_ar_noisy | offline | question_location | q4 asked at 61.1s but not detected |
| c08_ar_noisy | offline | answered_label | q1: answer not evaluated (question not located) |
| c08_ar_noisy | offline | answered_label | q3: answered=no, truth yes |
| c08_ar_noisy | offline | answered_label | q4: answer not evaluated (question not located) |
| c08_ar_noisy | offline | points_coverage | q1 point 1: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q1 point 2: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q2 point 1: partial, truth covered |
| c08_ar_noisy | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c08_ar_noisy | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c08_ar_noisy | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c08_ar_noisy | offline | points_coverage | q4 point 1: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q4 point 2: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c08_ar_noisy | offline | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'lower'} |
| c08_ar_noisy | offline | timestamps_inside_answer | observation at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | offline | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | offline | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c08_ar_noisy | offline | timestamps_inside_answer | follow-up evidence at 75.1s outside the true answer 42.5-60.4s (q3) |
| c09_ar_audio_only | llm | question_location | q3 placed at 26.9s, truth 35.7s (off by -8.9s) |
| c09_ar_audio_only | llm | answered_label | q2: answered=partial, truth yes |
| c09_ar_audio_only | llm | answered_label | q3: answered=no, truth yes |
| c09_ar_audio_only | llm | points_coverage | q2 point 2: not_covered, truth covered |
| c09_ar_audio_only | llm | points_coverage | q3 point 1: not_covered, truth covered |
| c09_ar_audio_only | llm | points_coverage | q3 point 2: not_covered, truth covered |
| c09_ar_audio_only | llm | points_coverage | q3 point 3: not_covered, truth covered |
| c09_ar_audio_only | llm | behavior_changes | q1: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c09_ar_audio_only | llm | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c09_ar_audio_only | offline | question_location | q3 placed at 26.9s, truth 35.7s (off by -8.9s) |
| c09_ar_audio_only | offline | answered_label | q3: answered=no, truth yes |
| c09_ar_audio_only | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q2 point 2: partial, truth covered |
| c09_ar_audio_only | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q3 point 3: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c09_ar_audio_only | offline | behavior_changes | q1: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c09_ar_audio_only | offline | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c10_en_strong | llm | behavior_changes | q2: normal answer flagged {'speech_rate_wpm': 'lower', 'loudness_var': 'lower'} |
| c10_en_strong | llm | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c10_en_strong | offline | answered_label | q5: answered=partial, truth yes |
| c10_en_strong | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q3 point 1: partial, truth covered |
| c10_en_strong | offline | points_coverage | q4 point 1: partial, truth covered |
| c10_en_strong | offline | points_coverage | q4 point 2: partial, truth covered |
| c10_en_strong | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c10_en_strong | offline | behavior_changes | q2: normal answer flagged {'speech_rate_wpm': 'lower', 'loudness_var': 'lower'} |
| c10_en_strong | offline | behavior_changes | q3: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c11_en_paraphrase_noexample | llm | answered_label | q3: answered=no, truth partial |
| c11_en_paraphrase_noexample | llm | behavior_changes | q2: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c11_en_paraphrase_noexample | llm | behavior_changes | q4: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c11_en_paraphrase_noexample | offline | answered_label | q2: answered=partial, truth yes |
| c11_en_paraphrase_noexample | offline | answered_label | q3: answered=yes, truth partial |
| c11_en_paraphrase_noexample | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q1 point 2: partial, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q4 point 1: partial, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | behavior_changes | q2: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c11_en_paraphrase_noexample | offline | behavior_changes | q4: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c12_en_not_asked_extra | llm | behavior_changes | q4: normal answer flagged {'speech_rate_wpm': 'lower'} |
| c12_en_not_asked_extra | llm | behavior_changes | q5: normal answer flagged {'speech_rate_wpm': 'lower'} |
| c12_en_not_asked_extra | llm | behavior_changes | extra question at 47.4s: normal answer flagged {'loudness_mean_db': 'lower', 'loudness_var': 'higher'} |
| c12_en_not_asked_extra | offline | answered_label | q5: answered=no, truth yes |
| c12_en_not_asked_extra | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q1 point 2: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q2 point 1: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q2 point 2: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 2: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 3: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c12_en_not_asked_extra | offline | behavior_changes | q4: normal answer flagged {'speech_rate_wpm': 'lower'} |
| c12_en_not_asked_extra | offline | behavior_changes | q5: normal answer flagged {'loudness_mean_db': 'lower'} |
| c12_en_not_asked_extra | offline | behavior_changes | extra question at 47.4s: normal answer flagged {'loudness_mean_db': 'lower'} |
| c13_en_silence_fillers_fast | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q1 point 2: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q2 point 2: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q4 point 1: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q4 point 2: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c14_en_short_long_offtopic | llm | behavior_changes | q5: normal answer flagged {'speech_rate_wpm': 'higher'} |
| c14_en_short_long_offtopic | offline | answered_label | q2: answered=no, truth partial |
| c14_en_short_long_offtopic | offline | answered_label | q3: answered=partial, truth no |
| c14_en_short_long_offtopic | offline | answered_label | q4: answered=partial, truth yes |
| c14_en_short_long_offtopic | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | points_coverage | q1 point 2: partial, truth covered |
| c14_en_short_long_offtopic | offline | points_coverage | q2 point 1: not_covered, truth partial |
| c14_en_short_long_offtopic | offline | points_coverage | q2 point 2: partial, truth not_covered |
| c14_en_short_long_offtopic | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | behavior_changes | q5: normal answer flagged {'speech_rate_wpm': 'higher'} |

## Most common failure pattern

**false_flag** — appears in 24 case×mode combinations (43 individual failures).

| Pattern | Case×mode | Individual failures |
|---|---|---|
| false_flag | 24 | 43 |
| points_disagree | 23 | 166 |
| answered_mismatch | 22 | 36 |
| question_located_wrong | 14 | 19 |
| question_not_located | 11 | 40 |
| timestamp_outside | 8 | 24 |
| change_not_flagged | 4 | 6 |
| timestamp_no_true_answer | 1 | 2 |

---

## النتائج (بالعربية)

مجموعة الاختبار: 15 مقابلة اصطناعية خيالية بوضوح (9 بالعربية و6 بالإنجليزية) مولّدة بتحويل النص إلى كلام في ويندوز.

| المعيار | Gemini (نموذج لغوي) | الوضع دون اتصال (--no-llm) |
|---|---|---|
| 1. مخرجات صالحة (الملف التالف ← رسالة خطأ واضحة) | نجحت 15 من 15 | نجحت 15 من 15 |
| 2. تحديد الأسئلة خلال ±3 ث وتمييز غير المطروح | نجحت 6 من 14 (الأسئلة 51/69) | نجحت 6 من 14 (الأسئلة 48/69) |
| 3. تصنيف الإجابة (نعم/جزئي/لا) مطابق للحقيقة | نجحت 4 من 14 (الإجابات 41/67 = 61 %) | نجحت 1 من 14 (الإجابات 37/67 = 55 %) |
| 4. اتفاق تغطية النقاط المتوقعة (الحالة ≥ 80٪) | نجحت 5 من 14 (الاتفاق 96/146 = 65.8 %) | نجحت 0 من 14 (الاتفاق 29/146 = 19.9 %) |
| 5. رصد التغيّرات المقصودة دون تنبيهات خاطئة | نجحت 1 من 14 (تغيّرات مرصودة 6/9; تنبيهات خاطئة في 23/53 إجابة عادية) | نجحت 2 من 14 (تغيّرات مرصودة 6/9; تنبيهات خاطئة في 20/50 إجابة عادية) |
| 6. كل توقيت ملاحظة داخل إجابتها | نجحت 9 من 14 (202 توقيتًا مفحوصًا) | نجحت 10 من 14 (188 توقيتًا مفحوصًا) |
| 7. لا محتوى محظور (يجب 15/15) | نجحت 15 من 15 | نجحت 15 من 15 |
| 8. ثبات النتائج (3 تشغيلات، 5 حالات) | 92/93 تسميات متطابقة = 98.9 % (3 تشغيلات × 5 حالات) | 92/92 تسميات متطابقة = 100.0 % (3 تشغيلات × 5 حالات) |
| 9. زمن المعالجة لكل دقيقة صوت (معالج CPU) | 73.6 s per audio دقيقة overall (median 71.2; 23.5 دقيقة audio in 28.8 دقيقة; heaviest: transcribing 42 %, video_analysis 30 %, answer_analysis 13 %) | re-analysis only (alignment + evaluation + report from cached features): 3.0 s per audio دقيقة |
| **النجاح الكامل (كل المعايير)** | **2 من 15** | **1 من 15** |

أكثر نمط فشل تكرارًا: **false_flag** (24 حالة×وضع). القائمة الكاملة للإخفاقات وأسبابها في الجدول الإنجليزي أعلاه.

## Notes / ملاحظات

* Offline mode re-uses the transcript, VAD and audio/video features computed in the Gemini run (they never use the LLM); only question alignment, answer evaluation, change detection and the report are re-run.
* Stability (8) re-runs alignment + answer evaluation 3 times on the first 5 cases with a report; labels = located/not, answered, and each expected-point status per entered question.
* Processing time (9) is the wall-clock time of the full Gemini-mode pipeline per case divided by the audio length; it includes Gemini network latency and, for the first case, model loading.
* Behavioral changes (5): long_silence→silence flag, fillers→filler flag, fast_speech→speech-rate flag, very_short/very_long→answer-length flag or the too_short/too_long content note. A false flag = any metric flag on an answer without an intentional change.
* Timestamps (6): observation, expected-point evidence and follow-up evidence times must fall between the end of the true question and the end of the true answer (±0.5 s).
* Forbidden content (7): English + Arabic keyword check over all generated report text (observations, follow-ups, trends, warnings, Gemini summaries) after removing the question texts and the fixed disclaimer; plus no score/rank/hire fields in the report.
* The recordings are TTS voices with a static image, so video indicators (movement) cannot be evaluated here.
