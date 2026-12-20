# Veri sözlüğü · v2

CSV dosyaları UTF-8, ayırıcı virgül ve ondalık ayıracı noktadır. Kimlikler metin, bayraklar 0 veya 1, indeksler tam sayı. frame ve slot sıfırdan, step ve round birden başlar. Bitiş kareleri ve blok sonları hariçtir. Tüm dosyaların sütun başlıkları aşağıda bulunur.

## Ortak kurallar

- agents.id ile profil tabloları id, deney ve kayıt tabloları agent üzerinden birleşir. Yalnız combined kipinde profile_variants satırı diğer tabloların aynı adlı alanlarını değiştirir. load_factor ve recovery_factor çarpan, fatigue ve sleep_pressure 0–100, diğer kişisel eğilimler 0–1 aralığındadır. overwork_min ve active_min dakika, tau_h ile half_life_h saat, consolidation_rate saat başına pekişme bütçesidir. Öğrenme katsayısı ve keşif olasılığı yalnız örtük güncelleme yapan düzeye aittir.
- motions.motion ve frames.motion eşleşir. frame parça içindedir. start_frame kaynak dosyadadır. COCO dizilimi 0 burun, 1–2 göz, 3–4 kulak, 5–6 omuz, 7–8 dirsek, 9–10 el bileği, 11–12 kalça, 13–14 diz ve 15–16 ayak bileği. Her çift sol, sağ sırasındadır. X,Y,Z kaynak birimindedir. Hız gövde boyu/saniye olarak el ve ayak bileklerinin ortalamasıdır. Gövde ölçeği omuz orta noktası ile kalça merkezi arasındaki medyan uzaklıktır.
- motion_qc ve benzerlikte pelvis merkeze alınır ve ortak gövde boyuna bölünür. delta iki kare arasındaki ortalama eklem uzaklığıdır. motor_index hız ve 250 ms yer değiştirme sıralarının ortalamasıdır. Uzman derecesi değildir. similarity her altıncı karede eş zamanlı ortalama poz uzaklığının negatif üstelidir. gap son ve ilk poz farkı, delta_velocity üç kareden hesaplanan hız farkı, cost ise gap + 3 × delta_velocity. native özgün kayıtta bitişikliği gösterir. 3.500 aday sıralama içinden maksimum ve ortalama kesim maliyetini düşüren, çeşitliliği ödüllendiren sıra seçilir.
- preview.make() her tur için pelvis merkezli görüntü karelerini üretir. Yapay kesim çevresinde 30 kare boyunca yumuşak geçiş uygulanır, kol ve bacak uzunlukları uç pozlara göre düzenlenir. preview_qc yalnız bu sürümün sıçrama ölçümüdür. Ayak kayması, denge ve müzik uyumu ayrıca görsel denetim gerektirir. Jüri orijinal frames verisini kullanır.
- rounds.start_s, show_s ve schedule.global_start_s deney başlangıcından, choreography.start_s ve end_s sahne başlangıcından itibaren saniyedir. transfer_map içindeki familiar önceki turda aynı geçişi, competing aynı başlangıçtan farklı bir geçişi belirtir. rounds.transitions benzersiz yönlü geçiş, native_edges toplam doğal bağlantı sayısıdır.
- schedule.slot ve coaching.slot_start aynı eksendedir. run_plan.run_id her koşuda benzersizdir. seeds.seed aynı deney tekrarlarını eşler. AB iki grubu kapsar. levels içindeki seçenekleri dikey çizgi ayırır. Simulate 0 yeniden puanlama, 1 simülasyon planıdır. Tablolar sonuç içermez.
- logs klasöründe ortak anahtarlar run_id, seed, experiment, level, agent, round ve slot. Hareket kayıtlarında trial ve step de kullanılır. Uygulanmayan alan boş bırakılır. Kontrol sinyali olmayan adımlarda reward boş, nötr ödül varsa 0 olur. Zaman hatası milisaniye, güç, hata oranı ve tahminler 0–1, jüri toplamı 0–100 ölçeğindedir. pose_error gövde uzunluğu cinsinden ham hata olup 1'i aşabilir. decision_source açık, örtük veya birleşik karar kaynağıdır. selection.status değerleri selected, reserve, below_threshold ve callback.
- config.json içindeki step_min, free, session_start_hour zaman sözleşmesidir. Jüri ve tur ağırlıklarının toplamı ayrı ayrı 1 olmalıdır. max ile başlayan ceza katsayıları dinçlikten düşülebilecek üst sınırları belirtir. show_fatigue_per_min dakika başına, show_sleep_event sahne başına eklenir. confidence_rate, anxiety_rate ve motivation_rate geri bildirim ya da durum güncellemesinin büyüklüğüdür. transfer_cap ve interference_cap tek geçişe uygulanır.

## data

- **actions.csv** (9 satır)
  action, fatigue_delta, active_min, supervised
- **agents.csv** (6 satır)
  id, cohort, profile, model
- **blocked_plan.csv** (88 satır)
  slot, action
- **choreography.csv** (180 satır)
  round, step, start_s, end_s, motion, phrase
- **coaching.csv** (4 satır)
  slot_start, slot_end, focus, feedback
- **cognitive_parameters.csv** (6 satır)
  id, wm_chunks, learning_rate, exploration, half_life_h, error_awareness
- **emotional_parameters.csv** (6 satır)
  id, motivation, confidence, anxiety, anxiety_sensitivity
- **error_types.csv** (7 satır)
  code, trigger
- **experiment_conditions.csv** (16 satır)
  experiment, cohort, factor, levels, primary_metric, schedule, repetitions
- **feedback_rules.csv** (7 satır)
  code, cue, next_practice
- **fixed_plan.csv** (88 satır)
  slot, action
- **frames.csv** (7200 satır)
  motion, frame, j0_x … j16_z
- **jury_criteria.csv** (4 satır)
  metric, weight, unit
- **motion_qc.csv** (40 satır)
  motion, frames, min_delta, max_delta, mean_delta, torso_scale
- **motions.csv** (40 satır)
  motion, source_file, start_frame, end_exclusive, fps, limb_speed, speed_quartile
- **movement_difficulty.csv** (40 satır)
  motion, speed_torso_s, displacement_250ms, motor_index
- **movement_similarity.csv** (1600 satır)
  src, dst, similarity, gap, delta_velocity, native, cost
- **personality_profiles.csv** (6 satır)
  id, ambition, planning, persistence, risk_tolerance, rest_priority
- **physical_parameters.csv** (6 satır)
  id, motor_prior, fatigue, load_factor, recovery_factor, overwork_min
- **preview_qc.csv** (67 satır)
  round, boundary_frame, start_frame, end_exclusive, raw_cut_delta, blended_peak_delta
- **probes.csv** (6 satır)
  probe, round_scope, slot, timing, measure
- **profile_variants.csv** (3 satır)
  id, ambition, planning, persistence, risk_tolerance, rest_priority, motivation, confidence, anxiety_sensitivity, error_awareness, motor_prior
- **round_context.csv** (4 satır)
  round, stakes
- **rounds.csv** (4 satır)
  round, level, start_s, show_s, steps, duration_s, unique_motions, transitions, shared_previous, avg_speed, native_edges
- **run_plan.csv** (5670 satır)
  run_id, experiment, factor, level, agent, seed, schedule, profile_mode, simulate
- **schedule.csv** (388 satır)
  round, slot, global_start_s, duration_s, action
- **seeds.csv** (30 satır)
  replicate, seed
- **sleep_parameters.csv** (6 satır)
  id, sleep_pressure, awake_tau_h, asleep_tau_h, consolidation_rate
- **sources.csv** (10 satır)
  source_file, sha256, frames, field, verification, official_exclusion_check
- **transfer_map.csv** (99 satır)
  round, src, dst, occurrences, familiar, competing
- **transitions.csv** (176 satır)
  round, from_step, to_step, src, dst, gap, delta_velocity, native, status

## logs

- **decisions.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, trial, step, chosen_motion, decision_source, confidence, rule_id, retrievals
- **emotion_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, motivation, confidence, anxiety, success
- **fatigue_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, fatigue, continuous_active_min, readiness
- **feedback.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, trial, step, target_motion, error_type, pose_error, timing_ms, cue, reward
- **forgetting_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, memory_id, hours, strength_before, strength_after
- **memory.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, trial, step, memory_type, key, old_value, new_value
- **metacognition_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, predicted, observed, calibration_error, strategy, target_motion
- **performances.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, order, pose, timing, continuity, score
- **probes.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, probe, condition, value
- **selection.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, weighted_total, final_score, status
- **sessions.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, action, reason, active_min
- **sleep_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, action, sleep_pressure, continuous_sleep_min, bonus
- **transfer_logs.csv** (0 satır)
  run_id, seed, experiment, level, agent, round, slot, src, dst, prior_strength, applied_gain, competing_loss
