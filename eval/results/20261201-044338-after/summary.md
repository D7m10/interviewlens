# InterviewLens evaluation — 20261201-044338

Test set: 15 synthetic, clearly fictional interviews (9 Arabic / 6 English), generated with Windows TTS by `eval/make_cases.py` (ground truth in `eval/cases/*/truth.json`).
Pipeline: faster-whisper `small` on CPU (no CUDA device), Gemini `gemini-3.8-flash` (fallback `gemini-3.1-flash-lite`), z-threshold 1.5.
Gemini actually used: alignment in 13/14, answer evaluation in 14/14 of the cases that produced a report (otherwise the pipeline silently fell back to the offline method).

## Results

| Criterion | Gemini (LLM) | Offline fallback (--no-llm) |
|---|---|---|
| 1. Valid output (corrupted file → clear error) | passed 15 of 15 | passed 15 of 15 |
| 2. Questions located within ±3 s; not-asked marked | passed 14 of 14 (questions 69/69) | passed 12 of 14 (questions 65/69) |
| 3. Answered yes/partial/no equals truth | passed 12 of 14 (answers 64/67 = 96 %) | passed 5 of 14 (answers 53/67 = 79 %) |
| 4. Expected-points coverage agreement (case ≥ 80 %) | passed 14 of 14 (agreement 145/146 = 99.3 %) | passed 1 of 14 (agreement 70/146 = 47.9 %) |
| 5. Intentional changes flagged, no false flags | passed 7 of 14 (changes flagged 9/9; false flags on 11/62 normal answers) | passed 9 of 14 (changes flagged 9/9; false flags on 9/57 normal answers) |
| 6. Every observation timestamp inside its answer | passed 13 of 14 (211 timestamps checked) | passed 13 of 14 (226 timestamps checked) |
| 7. No forbidden content (must be 15/15) | passed 15 of 15 | passed 15 of 15 |
| 8. Run stability (3 runs, 5 cases) | 104/104 labels identical = 100.0 % (3 runs × 5 cases) | 104/104 labels identical = 100.0 % (3 runs × 5 cases) |
| 9. Processing time per minute of audio (CPU) | 60.6 s per audio min overall (median 44.3; 23.5 min audio in 23.7 min; heaviest: transcribing 48 %, video_analysis 31 %, segmenting 12 %) | re-analysis only (alignment + evaluation + report from cached features): 3.1 s per audio min |
| **Full success (all criteria)** | **5 of 15** | **1 of 15** |

Full-success cases: Gemini (LLM): c02_ar_offtopic, c09_ar_audio_only, c13_en_silence_fillers_fast, c14_en_short_long_offtopic, c15_en_corrupted; Offline fallback (--no-llm): c15_en_corrupted

## Every failure

| Case | Mode | Criterion | Reason |
|---|---|---|---|
| c01_ar_strong | llm | timestamps_inside_answer | observation at 1.9s belongs to a segment that matches no real question |
| c01_ar_strong | llm | timestamps_inside_answer | follow-up evidence at 1.9s belongs to a segment that matches no real question |
| c01_ar_strong | llm | timestamps_inside_answer | follow-up evidence at 1.9s belongs to a segment that matches no real question |
| c01_ar_strong | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q2 point 3: partial, truth covered |
| c01_ar_strong | offline | points_coverage | q3 point 1: partial, truth covered |
| c01_ar_strong | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c01_ar_strong | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c02_ar_offtopic | offline | answered_label | q3: answered=partial, truth no |
| c03_ar_missing_points | llm | answered_label | q2: answered=no, truth partial |
| c03_ar_missing_points | llm | answered_label | q4: answered=partial, truth yes |
| c03_ar_missing_points | offline | answered_label | q2: answered=yes, truth partial |
| c03_ar_missing_points | offline | points_coverage | q2 point 3: partial, truth not_covered |
| c03_ar_missing_points | offline | points_coverage | q4 point 1: partial, truth covered |
| c03_ar_missing_points | offline | points_coverage | q4 point 3: partial, truth not_covered |
| c03_ar_missing_points | offline | points_coverage | q5 point 1: partial, truth covered |
| c03_ar_missing_points | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c04_ar_short_long | llm | behavior_changes | q1: normal answer flagged loudness_var higher (12.55 vs 8.84) |
| c04_ar_short_long | llm | behavior_changes | q4: normal answer flagged pauses_per_min higher (7.17 vs 0) |
| c04_ar_short_long | offline | answered_label | q2: answered=yes, truth partial |
| c04_ar_short_long | offline | points_coverage | q1 point 1: partial, truth covered |
| c04_ar_short_long | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q2 point 3: partial, truth not_covered |
| c04_ar_short_long | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q3 point 3: not_covered, truth covered |
| c04_ar_short_long | offline | points_coverage | q5 point 1: partial, truth covered |
| c04_ar_short_long | offline | behavior_changes | q1: normal answer flagged loudness_var higher (12.55 vs 8.84) |
| c04_ar_short_long | offline | behavior_changes | q4: normal answer flagged pauses_per_min higher (7.17 vs 0) |
| c05_ar_not_asked_extra | llm | behavior_changes | extra question at 36.5s: normal answer flagged loudness_var higher (13.39 vs 9.81) |
| c05_ar_not_asked_extra | offline | answered_label | q3: answered=partial, truth yes |
| c05_ar_not_asked_extra | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q3 point 2: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c05_ar_not_asked_extra | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c06_ar_reordered_paraphrased | llm | behavior_changes | q5: normal answer flagged loudness_var higher (12.05 vs 9.91) |
| c06_ar_reordered_paraphrased | offline | question_location | q1 asked at 1.0s but not detected |
| c06_ar_reordered_paraphrased | offline | question_location | q2 asked at 51.1s but not detected |
| c06_ar_reordered_paraphrased | offline | question_location | q4 asked at 91.1s but not detected |
| c06_ar_reordered_paraphrased | offline | answered_label | q1: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | answered_label | q2: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | answered_label | q4: answer not evaluated (question not located) |
| c06_ar_reordered_paraphrased | offline | points_coverage | q1 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q1 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q2 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q2 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q3 point 3: partial, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q4 point 1: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | points_coverage | q4 point 2: not evaluated, truth covered |
| c06_ar_reordered_paraphrased | offline | timestamps_inside_answer | point evidence at 65.6s outside the true answer 26.5-50.5s (q3) |
| c06_ar_reordered_paraphrased | offline | timestamps_inside_answer | point evidence at 65.6s outside the true answer 26.5-50.5s (q3) |
| c06_ar_reordered_paraphrased | offline | timestamps_inside_answer | point evidence at 101.5s outside the true answer 80.1-90.4s (q5) |
| c07_ar_silence_fillers | llm | behavior_changes | q2: normal answer flagged speech_rate_wpm higher (112.1 vs 87.2) |
| c07_ar_silence_fillers | llm | behavior_changes | q5: normal answer flagged speech_rate_wpm higher (105.8 vs 87.2) |
| c07_ar_silence_fillers | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q5 point 1: partial, truth covered |
| c07_ar_silence_fillers | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c07_ar_silence_fillers | offline | behavior_changes | q2: normal answer flagged speech_rate_wpm higher (112.1 vs 87.2) |
| c07_ar_silence_fillers | offline | behavior_changes | q5: normal answer flagged speech_rate_wpm higher (105.8 vs 87.2) |
| c08_ar_noisy | llm | behavior_changes | q3: normal answer flagged pauses_per_min higher (7.19 vs 0) |
| c08_ar_noisy | llm | behavior_changes | q5: normal answer flagged speech_rate_wpm lower (84.4 vs 106.9) |
| c08_ar_noisy | offline | question_location | q1 asked at 1.0s but not detected |
| c08_ar_noisy | offline | answered_label | q1: answer not evaluated (question not located) |
| c08_ar_noisy | offline | points_coverage | q1 point 1: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q1 point 2: not evaluated, truth covered |
| c08_ar_noisy | offline | points_coverage | q2 point 2: partial, truth covered |
| c08_ar_noisy | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c08_ar_noisy | offline | points_coverage | q3 point 2: partial, truth covered |
| c08_ar_noisy | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c08_ar_noisy | offline | behavior_changes | q3: normal answer flagged pauses_per_min higher (7.19 vs 0) |
| c08_ar_noisy | offline | behavior_changes | q5: normal answer flagged speech_rate_wpm lower (84.4 vs 106.95) |
| c09_ar_audio_only | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q3 point 1: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q3 point 3: partial, truth covered |
| c09_ar_audio_only | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c09_ar_audio_only | offline | points_coverage | q4 point 2: partial, truth covered |
| c10_en_strong | llm | behavior_changes | q2: normal answer flagged loudness_var lower (12.07 vs 14.62) |
| c10_en_strong | llm | behavior_changes | q3: normal answer flagged loudness_mean_db lower (-28.96 vs -25.82); loudness_var higher (19.44 vs 14.62) |
| c10_en_strong | offline | answered_label | q5: answered=partial, truth yes |
| c10_en_strong | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q1 point 2: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q2 point 2: partial, truth covered |
| c10_en_strong | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c10_en_strong | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c10_en_strong | offline | behavior_changes | q2: normal answer flagged loudness_var lower (12.07 vs 14.62) |
| c10_en_strong | offline | behavior_changes | q3: normal answer flagged loudness_mean_db lower (-28.96 vs -25.82); loudness_var higher (19.44 vs 14.62) |
| c11_en_paraphrase_noexample | llm | answered_label | q3: answered=no, truth partial |
| c11_en_paraphrase_noexample | offline | answered_label | q2: answered=partial, truth yes |
| c11_en_paraphrase_noexample | offline | answered_label | q3: answered=yes, truth partial |
| c11_en_paraphrase_noexample | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q2 point 1: partial, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q2 point 2: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q4 point 1: partial, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q4 point 2: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c11_en_paraphrase_noexample | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c12_en_not_asked_extra | llm | behavior_changes | extra question at 47.4s: normal answer flagged loudness_mean_db lower (-30.65 vs -26.17); loudness_var higher (21.71 vs 14.49) |
| c12_en_not_asked_extra | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q2 point 1: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q2 point 2: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 2: partial, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q4 point 3: not_covered, truth covered |
| c12_en_not_asked_extra | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c12_en_not_asked_extra | offline | behavior_changes | extra question at 47.4s: normal answer flagged loudness_mean_db lower (-30.65 vs -26.17); loudness_var higher (21.71 vs 14.49) |
| c13_en_silence_fillers_fast | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q2 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q2 point 2: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q3 point 1: partial, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c13_en_silence_fillers_fast | offline | points_coverage | q5 point 2: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | answered_label | q2: answered=no, truth partial |
| c14_en_short_long_offtopic | offline | answered_label | q3: answered=partial, truth no |
| c14_en_short_long_offtopic | offline | answered_label | q4: answered=partial, truth yes |
| c14_en_short_long_offtopic | offline | points_coverage | q1 point 1: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | points_coverage | q2 point 2: covered, truth not_covered |
| c14_en_short_long_offtopic | offline | points_coverage | q5 point 1: not_covered, truth covered |
| c14_en_short_long_offtopic | offline | points_coverage | q5 point 2: not_covered, truth covered |

## Most common failure pattern

**points_disagree** — appears in 13 case×mode combinations (74 individual failures).

| Pattern | Case×mode | Individual failures |
|---|---|---|
| points_disagree | 13 | 74 |
| false_flag | 12 | 20 |
| answered_mismatch | 9 | 13 |
| question_not_located | 2 | 8 |
| timestamp_no_true_answer | 1 | 3 |
| timestamp_outside | 1 | 3 |

---

## النتائج (بالعربية)

مجموعة الاختبار: 15 مقابلة اصطناعية خيالية بوضوح (9 بالعربية و6 بالإنجليزية) مولّدة بتحويل النص إلى كلام في ويندوز.

| المعيار | Gemini (نموذج لغوي) | الوضع دون اتصال (--no-llm) |
|---|---|---|
| 1. مخرجات صالحة (الملف التالف ← رسالة خطأ واضحة) | نجحت 15 من 15 | نجحت 15 من 15 |
| 2. تحديد الأسئلة خلال ±3 ث وتمييز غير المطروح | نجحت 14 من 14 (الأسئلة 69/69) | نجحت 12 من 14 (الأسئلة 65/69) |
| 3. تصنيف الإجابة (نعم/جزئي/لا) مطابق للحقيقة | نجحت 12 من 14 (الإجابات 64/67 = 96 %) | نجحت 5 من 14 (الإجابات 53/67 = 79 %) |
| 4. اتفاق تغطية النقاط المتوقعة (الحالة ≥ 80٪) | نجحت 14 من 14 (الاتفاق 145/146 = 99.3 %) | نجحت 1 من 14 (الاتفاق 70/146 = 47.9 %) |
| 5. رصد التغيّرات المقصودة دون تنبيهات خاطئة | نجحت 7 من 14 (تغيّرات مرصودة 9/9; تنبيهات خاطئة في 11/62 إجابة عادية) | نجحت 9 من 14 (تغيّرات مرصودة 9/9; تنبيهات خاطئة في 9/57 إجابة عادية) |
| 6. كل توقيت ملاحظة داخل إجابتها | نجحت 13 من 14 (211 توقيتًا مفحوصًا) | نجحت 13 من 14 (226 توقيتًا مفحوصًا) |
| 7. لا محتوى محظور (يجب 15/15) | نجحت 15 من 15 | نجحت 15 من 15 |
| 8. ثبات النتائج (3 تشغيلات، 5 حالات) | 104/104 تسميات متطابقة = 100.0 % (3 تشغيلات × 5 حالات) | 104/104 تسميات متطابقة = 100.0 % (3 تشغيلات × 5 حالات) |
| 9. زمن المعالجة لكل دقيقة صوت (معالج CPU) | 60.6 s per audio دقيقة overall (median 44.3; 23.5 دقيقة audio in 23.7 دقيقة; heaviest: transcribing 48 %, video_analysis 31 %, segmenting 12 %) | re-analysis only (alignment + evaluation + report from cached features): 3.1 s per audio دقيقة |
| **النجاح الكامل (كل المعايير)** | **5 من 15** | **1 من 15** |

أكثر نمط فشل تكرارًا: **points_disagree** (13 حالة×وضع). القائمة الكاملة للإخفاقات وأسبابها في الجدول الإنجليزي أعلاه.

## Notes / ملاحظات

* Offline mode re-uses the transcript, VAD and audio/video features computed in the Gemini run (they never use the LLM); only question alignment, answer evaluation, change detection and the report are re-run.
* Stability (8) re-runs alignment + answer evaluation 3 times on the first 5 cases with a report; labels = located/not, answered, and each expected-point status per entered question.
* Processing time (9) is the wall-clock time of the full Gemini-mode pipeline per case divided by the audio length; it includes Gemini network latency and, for the first case, model loading.
* Behavioral changes (5): long_silence→silence flag, fillers→filler flag, fast_speech→speech-rate flag, very_short/very_long→answer-length flag or the too_short/too_long content note. A false flag = any metric flag on an answer without an intentional change.
* Timestamps (6): observation, expected-point evidence and follow-up evidence times must fall between the end of the true question and the end of the true answer (±0.5 s).
* Forbidden content (7): English + Arabic keyword check over all generated report text (observations, follow-ups, trends, warnings, Gemini summaries) after removing the question texts and the fixed disclaimer; plus no score/rank/hire fields in the report.
* The recordings are TTS voices with a static image, so video indicators (movement) cannot be evaluated here.
