# Training loop state

Sahi ka hukm (2026-12-30): is model ko train karte rehna, aur best
karte rehna. Schedule: cron `esp32-intent-training-6h` har 1 ghante.
Run ruk jaye to agla run yahin se uthaye ga, is liye har run ke akhir
mein ye file update karo.

## Rules (Sahi ke, badalna nahi)
- 85/100 correct wali shart kam nahi hogi. Wrong function 0/200.
- V8 ya koi final test AI ke likhe jumlon par nahi. Final test sirf
  asli users ke naye jumlon par (HUMAN_CALIBRATION.md).
- Door lock asli lock se nahi judega. LED + confirm hi rahega.
- Har change ke baad: regression_bugs.py, calibration, firmware
  compile, merged bin, GitHub push, bundle zip.

## Current best
- Architecture: vocab 768 (696 real) x24 embedding + char-trigram
  subwords (256 buckets x24) + hidden 80. Params 27,953 INT8.
- Training: teacher (48/192) distillation, hard negatives (negated,
  question, past, two-command as UNKNOWN), typo augmentation 12%,
  context clauses 45%, per-intent 1200, dataset 25,000,
  number+chalao grammar variants FAN_SPEED/AC_TEMP ke liye aur
  dekh/check grammar variants GET_TEMPERATURE/GET_STATUS ke liye
  (2026-12-31, calib phrases train nahi keen).
- Calibration (INT8 shipped model par, 2027-01-02 07:14 run,
  seed 239 weights wahi, student epochs 160, purpose-clause 32%,
  quantity + non-device imperative + relative-adjustment hard
  negatives, emphatic particles to/bhi/hi kul 25%, repeat
  particles phir/phir se/wapas 12%, state-statement hard
  negatives 300, GET_STATUS positive augmentation 200):
  threshold 0.70, 64/64 correct accepted, 0 wrong, 0/40 unrelated
  accepted, INT8 argmax accuracy 100%. Regression 19/19 pass.
  Separation gap 0.477 (min valid conf 0.773, guard-passing OOD
  max 0.295), raw OOD max 0.639. Dataset 25,500 hai.
  Selection score mein raw OOD guard-dependence penalty
  (0.25 * max(0, raw_ood - max_ood)) ke saath safety-probe
  penalty bhi hai: report/state/relative/ability phrases (36 probes,
  selection only, train nahi hote) mein se har accepted probe
  -5. Safety_accepted 0/36, safety_max 0.000 (har probe guard
  ya UNKNOWN se reject hota hai).
  Guards: progressive-report (06:14 run, raha/rahi/rahe +
  hoon/hun/hai/hain; 14:14 run mein past progressive tha/thi/the
  bhi), completed-report (07:14 run, diya/di/
  diye/chuka/chuki/chuke; 08:14 run mein English past turned/
  locked/unlocked/switched/started/stopped/played bhi) aur
  future-report (08:14 run, future suffix unga/ungi/enge/ega/
  egi + hoga/hogi/honge, ya wala/wali/wale + hoon/hun/hai/
  hain; "karoge" polite request hai, marker nahi; 09:14 run
  mein English future bhi: subject pronoun i/we/he/she/they +
  will/shall, ya am/is/are + going to; "will you ..." polite
  request hai, marker nahi) aur wish/hypothetical (10:14 run,
  kaash/kash/wish ya hota/hoti/hote, karta/karti/karte;
  "agar" akela marker nahi, conditional command chalta hai) - sab bina
  asal imperative ke reject, firmware + python selection
  mirror dono. Completed guard ki wajah se threshold 0.76 ->
  0.70 wapas aa gaya tha aur valid-side margin 0.013 -> 0.073
  ho gaya tha. Weights wahi seed 239 hain (model.h md5
  11b41d03... barqarar). SAHI KA FAISLA (2027-01-02 12:41):
  "chahiye" wala jumla ("light on karni chahiye") COMMAND
  samjha jaye, accepted rakho - 12:14 run ka obligation guard
  isi liye revert kar diya gaya, dobara mat lagao.
- Note: pehle calibration float model par hoti thi, is liye report
  63/64 tha lekin shipped INT8 model th=0.80 par asal mein 62/64
  accept karta tha. Ab selection + threshold INT8 par hota hai.

## Next ideas (ek run mein ek)
1. Board demo output aaye to inference_us/free heap README mein.
2. Asli users ke jumle aayen to calibration un par, phir final test.
3. Log analysis se unknown words vocab mein.
4. ~~Seed/epoch sweep~~ DONE 2026-12-31: seeds 3/17/29/43, INT8
   calib par seed 3 best (63/64 @ th 0.76; 17 aur 29 sirf 60/64,
   43 bhi 63/64 lekin th 0.73). Weights pehle wale hi nikle, sirf
   threshold 0.80 -> 0.76 theek hua, shipped accepted 62 -> 63/64.
   Agli dafa zyada seeds ya epoch sweep tabhi jab waqt ho; asal
   rukawat "ac ko 24 par chalao" (conf 0.539) jaisi phrasing hai -
   us ke liye number+chalao pattern ki grammar augmentation
   (calib phrase train kiye baghair) agla idea hai.
   DONE 2026-12-31 03:14: grammar variants add hue, target conf
   0.899 ho gaya lekin "temperature dekh lo" gir gaya, net 63/64.
5. ~~GET_TEMPERATURE/GET_STATUS dekh/check grammar~~ DONE
   2026-12-31 06:12: dono purane target pass, lekin
   "thandak ke liye ac on karo" (0.696) gir gaya, net 63/64.
   Agla: "ke liye" purpose-clause variants AC_ON aur doosre
   ON intents ke liye (calib phrase train kiye baghair), ya
   zyada seeds (8+) taake teeno patterns ek saath pass hon.
   TRIED 2026-12-31 08:14: purpose-clause 22% par lagaya to
   calib gir gaya (neeche run log), change wapas liya.
   DONE 2026-12-31 09:14: 10 seeds bina data change ke, best
   phir 63/64 (seed 11, th 0.78); seed sweep ab train.py mein
   10 seeds hai.
   DONE 2026-12-31 12:14: OOD driver dhoonda - threshold ek hi
   phrase type rok raha tha (gaane ke baare mein sawaal, MUSIC_PLAY
   0.774; agla driver 0.434). Attribution-question hard negatives
   (400, neighbouring compositions, OOD phrase train nahi ki) se
   calib 64/64, threshold 0.70, regression 19/19. Purpose-clause
   ki zaroorat nahi padi.
   TRIED 2026-12-31 10:14/11:14: purpose-clause 6% + ke-liye
   OOD negatives par calib 64/64 lekin regression 18/19 (sab
   seeds reg 4/5, threshold 0.86+), change wapas liya, purana
   best restore. Agla: OOD threshold-push ki wajah dhoondo, ya
   ensemble/sequence feature. Poora sweep run limit se lamba
   hai - SEED_SUBSET batches use karo.
6. Ensemble do chhote model, vote + margin.
7. Sequence feature: pehla/akhri lafz embedding alag se.

## Run log
- 2026-12-31 00:14 PKT run: seed sweep (3/17/29/43) + INT8-based
  calibration. Chosen seed 3, weights unchanged, threshold
  0.80 -> 0.76. Shipped INT8 calib accepted 62/64 -> 63/64,
  wrong 0, unrelated accepted 0/40, regression 19/19.
  Firmware: flash 374,345 B, static RAM 19,832 B (linker numbers).
  Calibration numbers final pass nahi hain; final test asli users
  ke naye jumlon par hoga, 85 wali shart waisi ki waisi hai.
- 2026-12-31 03:14 PKT run: number+chalao grammar augmentation
  (FAN_SPEED/AC_TEMP neighbouring variants, calib phrases nahi).
  Seed sweep 3/17/29/43 = 61/63/59/61, chosen seed 17, threshold
  0.78. Calib 63/64, wrong 0, unrelated 0/40, regression 19/19.
  "ac ko 24 par chalao" 0.539 -> 0.899 accepted, "temperature dekh
  lo" 0.786 -> 0.490 rejected; net headline same, is liye Sahi ko
  behtari ka message nahi bheja. Firmware compile OK: flash
  374,345 B, static RAM 19,832 B. Merged bin (0x0) aur bundle zip
  refresh hue. GitHub snapshot push approval timeout ki wajah se
  nahi hua (2 attempts, remote head abhi bhi 6c548aa hai, sync
  record advance nahi kiya); push ke liye Sahi ki approval chahiye.
  Agla idea: dekh/check grammar ya zyada seeds.
- 2026-12-31 06:12 PKT run: dekh/check grammar augmentation
  (GET_TEMPERATURE/GET_STATUS neighbouring variants, calib phrases
  nahi). Seed sweep 3/17/29/43 = 63/62/61/63, chosen seed 43
  (threshold 0.77 > seed 3 ka 0.76). Calib 63/64, wrong 0,
  unrelated 0/40, regression 19/19. "temperature dekh lo"
  0.490 -> 0.975 accepted, "ac ko 24 par chalao" 0.865 accepted,
  lekin "thandak ke liye ac on karo" 0.696 rejected; net headline
  same, is liye Sahi ko behtari ka message nahi bheja. Firmware
  compile OK: flash 374,345 B, static RAM 19,832 B. Merged bin
  (0x0) aur bundle zip goal files mein refresh hue. GitHub push
  try kiya (train.py, model.h, metrics.json, TRAINING_LOOP.md)
  lekin service restart ki wajah se push land nahi hua; remote
  head abhi bhi 6c548aa hai, sync record advance nahi kiya.
  Push ke liye Sahi ki approval chahiye.
- 2026-12-31 08:14 PKT run: "ke liye" purpose-clause augmentation
  (LIGHT_ON/FAN_ON/AC_ON/ALARM_ON/MUSIC_PLAY neighbouring variants,
  22% rate, calib phrases nahi). Seed sweep 3/17/29/43 =
  48/52/53/60, chosen seed 43 threshold 0.91, calib 60/64, wrong 0,
  unrelated 0/40. Th=0.70 par 64/64 correct tha lekin 1 unrelated
  accept ho raha tha, is liye safe threshold 0.91 tak gaya aur
  headline purane best 63/64 se bura raha. Change WAPAS liya:
  train.py, model.h, metrics.json, vocabulary.json,
  test_inputs.json, intent_int8.bin purane best (seed 43, th 0.77,
  63/64) par restore kiye, regression 19/19 dobara pass verify
  kiya. Firmware/bin/zip/GitHub refresh nahi kiya kyun ke shipped
  model wahi purana best hai. Sahi ko message nahi bheja (koi
  behtari nahi, koi rukawat nahi). Calibration final pass nahi
  hai; 85 wali shart waisi ki waisi hai.
- 2026-12-31 09:14 PKT run: seed sweep 4 -> 10 seeds
  (3/17/29/43/5/11/23/37/53/71), data change koi nahi.
  Sweep = 63/62/61/63/59/63/58/59/63/63, chosen seed 11,
  threshold 0.78. Calib 63/64, wrong 0, unrelated 0/40,
  regression 19/19. "thandak ke liye ac on karo" 0.665 rejected
  raha; headline same, sirf threshold 0.77 -> 0.78, is liye
  Sahi ko behtari ka message nahi bheja. Firmware compile OK:
  flash 374,345 B, static RAM 19,832 B. Merged bin (0x0) aur
  bundle zip goal files mein refresh hue. GitHub push is run
  ke akhir mein try kiya gaya; natija agle run log / sync
  record se confirm hoga, approval na mile to push pending
  rahega aur sync record advance nahi hoga. Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai.
- 2026-12-31 10:14 + 11:14 PKT runs: "ke liye" purpose-clause
  kam rate (6%, ON intents) + "ke liye" OOD hard negatives (300)
  lagaya. Calib 64/64 (seed 23, th 0.86, wrong 0, unrelated 0/40)
  lekin regression 18/19: "light on karo na" conf 0.767 < th 0.86
  reject ho gaya. Selection mein regression positives (5 known-good
  commands, har toota positive -5) jode, phir poora 10-seed sweep
  dobara verify kiya: seeds 3/17/29/43/5/11/23/37/53/71 calib
  61/44/46/58/62/40/64/63/62/59, sab ke sab reg_pos 4/5 aur
  threshold 0.86-0.97 - purpose change ne OOD separation kharab
  kar ke threshold upar dhakel diya, koi seed regression 19/19
  nahi de saka. Change WAPAS liya: purpose augmentation aur
  ke-liye OOD negatives train.py se hataye, purana best (seed 11,
  th 0.78, calib 63/64) GitHub commit 0a137bc se restore kiya
  (model.h, metrics.json; intent_int8.bin model.h se dobara
  banaya), regression dobara 19/19 pass verify kiya. Firmware
  bin/zip goal files mein wahi purana best hai, refresh nahi
  kiya. Train.py mein do cheezen reh gayin: regression-positive
  selection constraint, aur SEED_SUBSET env (subset seeds train
  karna, skipped seeds RNG advance kar ke exact replication;
  poora 10-seed sweep ~30 minute ki run limit se zyada leta hai,
  is liye subset batches use karo). Sahi ko message nahi bheja
  (koi behtari nahi). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai. Agla idea: purpose-clause is tareeqe
  se nahi; pehle ye dekho ke kaun si OOD phrase threshold upar
  dhakelti hai, ya sequence feature / ensemble try karo.
- 2026-12-31 11:14/12:27 PKT run (retry): naye seeds try kiye, data
  change koi nahi. Seed list ke akhir mein 2/13/19/31/47/61 jode
  (purani order waisi hi, SEED_SUBSET replication barqarar).
  Pehla batch (2/13/19/31) service restart/SIGTERM se beech mein
  ruka, natije mil gaye thay: calib 63/61/63/63, sab wrong 0,
  unrelated 0/40, reg_pos 5/5, thresholds 0.80/0.83/0.78/0.83.
  Doosra batch (47/61) mukammal hua: 62/63, wrong 0, unrelated
  0/40, reg_pos 5/5, thresholds 0.85/0.79. Kul 16 seeds mein koi
  64/64 nahi aaya, headline purane best 63/64 (seed 11, th 0.78)
  se behtar nahi hua, is liye shipped model purana best hi rakha:
  seed 61 ka export bundle zip se purane model.h/metrics par
  restore kiya (md5 pehle wala hi), regression dobara 19/19 pass
  verify kiya. Firmware/bin/zip refresh nahi kiya kyun ke shipped
  model wahi hai. Train.py mein naye seeds reh gaye taake agli
  dafa subset se aur seeds try ho saken. Sahi ko message nahi
  bheja (koi asal behtari nahi). Calibration final pass nahi hai;
  85 wali shart waisi ki waisi hai. Agla idea: seed sweep se 64
  nahi mil raha, ab sequence feature ya ensemble, ya pehle ye
  dekho kaun si OOD phrase threshold upar dhakelti hai.
- 2026-12-31 12:14 PKT run: pehle shipped model ki diagnosis -
  threshold 0.78 sirf ek OOD phrase type ki wajah se tha (gaane ke
  baare mein sawaal "kis ne gaya" type, MUSIC_PLAY conf 0.774,
  guard-passing; agla OOD driver sirf 0.434), aur reject hone wala
  calib command "thandak ke liye ac on karo" 0.665 par tha.
  Ek change: attribution-question hard negatives 400 (music object
  + "kis ne likha/banaya, kis ka hai" type neighbouring
  compositions; OOD phrase khud train nahi ki, calib unseen raha).
  Subset sweep seeds 11/3/43/61: sab 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, thresholds 0.69/0.70/0.70/0.68; chosen seed 3,
  threshold 0.70. Calib 63/64 -> 64/64, "thandak ke liye ac on karo"
  0.665 -> 0.753 accepted, sab se ooncha guard-passing OOD ab 0.533
  ("padhai karni hai"). Regression 19/19 pass. Firmware compile OK:
  flash 374,345 B, static RAM 19,832 B. Merged bin (0x0) aur bundle
  zip goal files mein refresh hue. GitHub snapshot push is run mein
  try kiya; natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (asal behtari hai). Calibration final pass nahi
  hai; 85 wali shart waisi ki waisi hai, final test asli users ke
  naye jumlon par hoga. Agla idea: board demo output (inference_us/
  free heap) ya asli users ke jumle; model side par ab margin
  barhana (calib min conf vs OOD max) ya sequence feature.
- 2026-12-31 13:14 PKT run: margin barhana. Selection mein
  separation gap joda, fresh seeds 83/97/101/113 list ke akhir mein.
  Pehla batch (3/83/97/101) SIGTERM se ruka, natije mil gaye: sab
  64/64 lekin seed 83 ka raw gap 0.323 hote hue min_valid 0.708
  threshold 0.70 ke bilkul qareeb tha - raw gap gumrah karta hai.
  Selection balanced margin (min(min_valid-th, th-max_ood)) par
  theek ki, doosra batch 11/43/61/113 mukammal hua: sab 64/64,
  wrong 0, unrelated 0/40, reg_pos 5/5. Chosen seed 113, th 0.70,
  gap 0.278 (min_valid 0.758, max_ood 0.481) purane seed 3 ke
  0.220 (0.753/0.533) se behtar har pehlu mein. Regression 19/19.
  Firmware compile OK: flash 374,345 B, static RAM 19,832 B.
  Merged bin (0x0) aur bundle zip goal files mein refresh hue.
  GitHub snapshot push is run mein try kiya; natija sync record se
  confirm hoga. Sahi ko behtari ka message bheja (margin asal mein
  barha, numbers ke saath). Calibration final pass nahi hai; 85
  wali shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: board demo output (inference_us/free
  heap) ya asli users ke jumle; model side par sequence feature
  ya ensemble, seed sweep se margin ab ahista barh raha hai.
- 2026-12-31 14:14 PKT run: student epochs 120 -> 160. Pehla batch
  seeds 43/11/61/113: sab 64/64, wrong 0, unrelated 0/40, reg_pos
  5/5, gaps 0.316/0.207/0.221/0.360, min_valid 0.751/0.707/0.767/
  0.758, max_ood 0.434/0.499/0.546/0.398. Balanced margin akela
  seed 61 chunta tha (margin 0.067 lekin max_ood 0.546), jab ke
  seed 113 OOD side par zyada safe hai (margin 0.058, gap 0.360,
  max_ood 0.398) aur purane best ko har pehlu mein barabar ya
  behtar hai. Selection mein 0.25*gap tie-break joda (total bonus
  cap 0.9, ek correct se kam), seeds 61/113 dobara train kar ke
  seed 113 chosen verify kiya (score 64.15 vs 64.12, exact
  replication). Calib 64/64, wrong 0, unrelated 0/40, threshold
  0.70, gap 0.278 -> 0.360. Regression 19/19 pass. Firmware compile
  OK: flash 374,345 B, static RAM 19,832 B. Merged bin (0x0) aur
  bundle zip goal files mein refresh hue. GitHub snapshot push is
  run mein try kiya; natija sync record se confirm hoga. Sahi ko
  behtari ka message bheja (OOD margin asal mein barha, numbers ke
  saath). Calibration final pass nahi hai; 85 wali shart waisi ki
  waisi hai, final test asli users ke naye jumlon par hoga. Agla
  idea: board demo output (inference_us/free heap) ya asli users
  ke jumle; model side par sequence feature ya ensemble, ya epochs
  200 try karna (160 se faida mila hai).
- 2026-12-31 15:04 PKT run (retry, mukammal 16:34): student epochs
  160 -> 200 try kiya, subset seeds 3/43/61/113. Sab 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, threshold 0.70. Gaps 0.287/0.324/
  0.311/0.351, min_valid 0.767/0.774/0.766/0.762, max_ood 0.481/
  0.450/0.455/0.412. Chosen seed 43 (score 64.15) ka balanced
  margin 0.074 purane best seed 113 (160 epochs) ke 0.058 se zyada
  tha, lekin separation gap 0.324 < 0.360 aur max_ood 0.450 > 0.398
  - OOD side par kam safe, is liye asal behtari nahi mani. Change
  WAPAS liya: epochs 160, model.h/metrics/vocab/bin/test_inputs
  purane best par restore (md5 pehle wala hi), regression dobara
  19/19 pass verify kiya. Firmware/bin/zip/GitHub refresh nahi
  kiya kyun ke shipped model wahi purana best hai (seed 113,
  th 0.70, calib 64/64, gap 0.360). Sahi ko message nahi bheja
  (koi asal behtari nahi, koi rukawat nahi). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: epochs aur barhana
  faida nahi de raha, ab sequence feature ya ensemble, ya board
  demo output / asli users ke jumle.
- 2026-12-31 16:14 PKT run: fresh seeds 160 epochs par. Seeds
  83/97/101 pehle sirf 120 epochs par try hue thay, naye seeds
  127/131/139/149 list ke akhir mein jode (order/replication
  barqarar). Subset batch 83/97/101/127: sab 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, threshold 0.70. Gaps 0.262/0.223/
  0.281/0.341, min_valid 0.727/0.753/0.740/0.736, max_ood 0.466/
  0.530/0.459/0.395, scores 64.09/64.11/64.11/64.12. Chosen seed
  127 purane best seed 113 (gap 0.360, min_valid 0.758, max_ood
  0.398, score 64.15) se behtar nahi - gap chhota, valid side
  margin 0.036 < 0.058, sirf max_ood 0.003 behtar. Asal behtari
  nahi mani, change WAPAS liya: model.h/metrics/vocab/bin/
  test_inputs purane best par restore (md5 pehle wala hi),
  regression dobara 19/19 pass verify kiya. Train.py mein naye
  seeds reh gaye. Firmware/bin/zip/GitHub refresh nahi kiya kyun
  ke shipped model wahi purana best hai (seed 113, th 0.70, calib
  64/64, gap 0.360). Sahi ko message nahi bheja (koi asal behtari
  nahi, koi rukawat nahi). Calibration final pass nahi hai; 85
  wali shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: seeds 131/139/149 abhi 160 par
  baqi hain lekin seed sweep se margin ab nahi barh raha (kul 8
  seeds 160 par try ho chuke), ab sequence feature ya ensemble,
  ya board demo output / asli users ke jumle.
- 2026-12-31 17:14 PKT run: EMB_DIM 24 -> 32 (word+char embeddings,
  params 27,953 -> 36,785), subset batches 43/61/113/131 aur
  83/127/139/149. Sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5,
  threshold 0.70. Best seed 131: gap 0.375 (purane 0.360 se zyada),
  max_ood 0.374 (0.398 se behtar) lekin min_valid 0.749 < 0.758,
  balanced margin 0.049 < 0.058 aur selection score 64.14 < purane
  best 64.15 - bare model ke badle asal behtari nahi mani. Change
  WAPAS liya: common.py, model.h/metrics/vocab/bin/test_inputs
  purane best par restore (md5 pehle wala hi), regression dobara
  19/19 pass verify kiya. Firmware/bin/zip/GitHub refresh nahi
  kiya kyun ke shipped model wahi purana best hai (seed 113,
  th 0.70, calib 64/64, gap 0.360). Sahi ko message nahi bheja
  (koi asal behtari nahi, koi rukawat nahi). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: sequence feature ya
  ensemble, ya board demo output / asli users ke jumle; capacity
  (epochs/emb_dim/seeds) se margin ab nahi barh raha.
- 2026-12-31 18:14 PKT run: purpose-clause augmentation retry.
  Diagnosis: shipped model mein guard-passing OOD sirf ek phrase
  (0.398), gap ka driver kamzor calib command "thandak ke liye ac
  on karo" (0.758) tha. Purpose augmentation 08:14/10:14 par is
  liye fail hua tha ke threshold attribution-question OOD (0.774)
  ki wajah se ooncha tha; wo driver 12:14 par fix ho chuka hai.
  Change: ON intents (LIGHT_ON/FAN_ON/AC_ON/ALARM_ON/MUSIC_PLAY)
  ke 18% examples par "{purpose} ke liye" prepend, in-place,
  separate RNG (baqi dataset identical), calib phrase train nahi
  ki ("thandak" AC_ON ke liye jaan boojh kar nahi rakha). Subset
  seeds 43/61/113/127: sab 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5. Gaps 0.409/0.348/0.370/0.451, min_valid 0.819/
  0.836/0.849/0.851, max_ood 0.410/0.488/0.479/0.401. Chosen seed
  127, threshold 0.70, score 64.26 (purana best 64.15), gap
  0.360 -> 0.451, min_valid 0.758 -> 0.851, max_ood 0.398 ->
  0.401 (taqreeban waisa hi), balanced margin 0.058 -> 0.151.
  Regression 19/19 pass. Firmware compile OK: flash 374,345 B,
  static RAM 19,832 B. Merged bin (0x0) aur bundle zip goal files
  mein refresh hue. GitHub snapshot push is run mein try kiya;
  natija sync record se confirm hoga. Sahi ko behtari ka message
  bheja (asal behtari hai, numbers ke saath). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test
  asli users ke naye jumlon par hoga. Agla idea: board demo output
  (inference_us/free heap) ya asli users ke jumle; model side par
  ab sequence feature ya ensemble, ya purpose rate barha kar
  (18% -> 25%) margin aur check karna.
- 2026-12-31 19:14 PKT run: purpose-clause rate 18% -> 25%
  (ON intents, calib phrase train nahi ki). Subset seeds
  43/61/113/127: sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5,
  threshold 0.70. Gaps 0.453/0.402/0.461/0.501, min_valid 0.824/
  0.860/0.849/0.853, max_ood 0.371/0.458/0.388/0.352. Chosen seed
  127, score 64.28 (purana best 64.26), gap 0.451 -> 0.501,
  min_valid 0.851 -> 0.853, max_ood 0.401 -> 0.352, balanced
  margin 0.151 -> 0.153 - har pehlu barabar ya behtar, asal
  behtari mani. Regression 19/19 pass. Firmware compile OK: flash
  374,345 B, static RAM 19,832 B. Merged bin (0x0) aur bundle zip
  goal files mein refresh hue. GitHub snapshot push is run mein
  try kiya; natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (asal behtari hai, numbers ke saath). Calibration
  final pass nahi hai; 85 wali shart waisi ki waisi hai, final
  test asli users ke naye jumlon par hoga. Agla idea: board demo
  output (inference_us/free heap) ya asli users ke jumle; model
  side par purpose rate 25% -> 32% check karna, ya sequence
  feature / ensemble.
- 2026-12-31 20:14 PKT run: purpose-clause rate 25% -> 32%
  (ON intents, calib phrase train nahi ki). Subset seeds
  43/61/113/127: sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5,
  threshold 0.70. Gaps 0.841/0.548/0.872/0.872, min_valid 0.841/
  0.859/0.872/0.872, max_ood 0.000/0.312/0.000/0.000. Chosen seed
  113, score 64.39 (purana best 64.28), gap 0.501 -> 0.872,
  min_valid 0.853 -> 0.872, guard-passing OOD ab koi nahi (pehle
  max 0.352), balanced margin 0.153 -> 0.172 - har pehlu barabar
  ya behtar, asal behtari mani. Host check: saari 40 OOD phrases
  UNKNOWN ya unknown-words guard se reject (kuch raw conf ooncha
  hai, masalan battery/petrol GET_TEMPERATURE 0.98/0.97 lekin
  known-ratio guard rokta hai - ye guard par inhisaar note karne
  wali baat hai). Regression 19/19 pass. Firmware compile OK:
  flash 374,345 B, static RAM 19,832 B. Merged bin (0x0) aur bundle
  zip goal files mein refresh hue. GitHub snapshot push is run mein
  try kiya; natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (asal behtari hai, numbers ke saath). Calibration
  final pass nahi hai; 85 wali shart waisi ki waisi hai, final test
  asli users ke naye jumlon par hoga. Agla idea: board demo output
  (inference_us/free heap) ya asli users ke jumle; model side par
  purpose rate 32% -> 40% check karna, ya unknown-words guard par
  inhisaar kam karna (battery/petrol type OOD hard negatives), ya
  sequence feature / ensemble.
- 2026-12-31 22:14 PKT run: purpose-clause rate 32% -> 40%
  (ON intents, calib phrase train nahi ki). Subset seeds
  43/61/113/127: sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5,
  threshold 0.70. Gaps 0.428/0.450/0.477/0.818, min_valid 0.804/
  0.851/0.841/0.818, max_ood 0.375/0.401/0.364/0.000, scores
  64.21/64.26/64.26/64.32. Chosen seed 127 purane best seed 113
  (32%, score 64.39, gap 0.872, min_valid 0.872, max_ood 0.000,
  balanced margin 0.172) se bura raha - gap aur min_valid dono
  kam, balanced margin 0.118. Purpose rate ka faida 32% par ruk
  gaya hai. Change WAPAS liya: train.py, model.h, metrics.json,
  vocabulary.json, intent_int8.bin, test_inputs.json purane best
  par restore (md5 pehle wala hi: model.h 0910725b..., metrics
  99117bf5...), regression dobara 19/19 pass verify kiya.
  Firmware/bin/zip/GitHub refresh nahi kiya kyun ke shipped model
  wahi purana best hai (seed 113, th 0.70, calib 64/64, gap
  0.872). Sahi ko message nahi bheja (koi asal behtari nahi, koi
  rukawat nahi). Calibration final pass nahi hai; 85 wali shart
  waisi ki waisi hai, final test asli users ke naye jumlon par
  hoga. Agla idea: purpose rate aur nahi barhana; unknown-words
  guard par inhisaar kam karna (battery/petrol type OOD hard
  negatives, OOD phrases train kiye baghair), ya sequence
  feature / ensemble, ya board demo output / asli users ke jumle.
- 2027-01-01 00:14 PKT run: pichla run adhoora mila - quantity-
  question hard negatives (400, neighbouring objects; OOD phrases
  aur battery/petrol/bill/paise train nahi kiye) train.py mein thay
  aur seeds 43/61/113/127 ka model export ho chuka tha (chosen seed
  113, score 64.32, gap 0.813, min_valid 0.813, max_ood 0.000)
  lekin TRAINING_LOOP update / ship-revert faisla nahi hua tha.
  Is run mein pehle raw OOD check kiya: purane best par sab se
  ooncha raw non-UNKNOWN conf 0.982 tha (2 phrases 0.70 se oopar,
  sirf unknown-words guard rok raha tha), quantity model par ye
  0.507 hai (0 phrases 0.70 se oopar). Phir fresh seeds 83/97/101/
  131 try kiye: sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5,
  scores 64.25/64.17/64.31/64.17 - quantity seed 113 (64.32) se
  behtar koi nahi. Faisla: quantity seed 113 SHIP kiya, kyun ke
  calib 64/64 aur regression 19/19 barqarar hai, min_valid 0.813
  threshold 0.70 se oopar hai, aur guard-dependence asal mein
  bohat kam hui hai (raw OOD max 0.982 -> 0.507); calib margin
  ki chhoti kami (gap 0.872 -> 0.813) is ke muqable mein qubool
  ki. Firmware compile OK: flash 374,345 B, static RAM 19,832 B.
  Merged bin (0x0) aur bundle zip goal files mein refresh hue.
  GitHub snapshot push is run mein try kiya; natija sync record se
  confirm hoga. Sahi ko behtari ka message bheja (guard-dependence
  kam hona asal behtari hai, numbers ke saath). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: board demo output
  (inference_us/free heap) ya asli users ke jumle; model side par
  sequence feature / ensemble, ya raw OOD max ko selection score
  mein shamil karna taake aane wale changes guard-dependence
  wapas na barha dein.
- 2027-01-01 01:14 PKT run: emphatic "to" particle augmentation.
  Diagnosis: shipped model ke sab se kamzor calib commands "object
  to verb" phrasings thay (min_valid 0.813) aur Roman Urdu "to"
  training mein tha hi nahi (sirf English "to"). Change: eligible
  non-UNKNOWN examples ke 25% mein leading object ke baad "to"
  in-place lagaya (~1,127 examples), calib/OOD exact match skip
  kiya, separate RNG. Saath raw_ood_max metrics/sweep mein record
  karna shuru kiya (measurement only, selection waisa hi). Subset
  seeds 43/61/113/127: sab 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, threshold 0.70, gaps 0.480/0.554/0.819/0.547,
  min_valid 0.817/0.854/0.819/0.817, raw_ood 0.593/0.533/0.484/
  0.593. Chosen seed 113, score 64.32: purane best se gap
  0.813 -> 0.819, min_valid 0.813 -> 0.819, raw OOD max
  0.507 -> 0.484, max_ood 0.000 barqarar - har pehlu barabar ya
  behtar, asal behtari mani (chhoti lekin saaf). Regression
  19/19 pass. Firmware compile, merged bin (0x0) aur bundle zip
  goal files mein refresh. GitHub snapshot push service restart
  ki wajah se land nahi hua (remote head abhi bhi 8ee9451 hai,
  sync record advance nahi kiya, pending approval koi nahi);
  agla run push dobara try kare. Sahi ko behtari ka message bheja
  (numbers ke saath). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye jumlon
  par hoga. Agla idea: board demo output (inference_us/free heap)
  ya asli users ke jumle; model side par non-device imperative
  hard negatives (raw OOD driver "likh do / start karo" type,
  OOD phrases train kiye baghair) ya sequence feature / ensemble.
- 2027-01-01 04:14 PKT run: non-device imperative hard negatives
  (400, neighbouring objects incl. unsupported devices tv/computer/
  fridge; OOD phrases aur un ke objects train nahi kiye). Dataset
  24,200 -> 24,600. Subset seeds 43/61/113/127: sab 64/64, wrong
  0, unrelated 0/40, reg_pos 5/5. Gaps 0.454/0.541/0.419/0.432,
  min_valid 0.821/0.883/0.839/0.856, raw_ood 0.424/0.342/0.420/
  0.424. Chosen seed 61, threshold 0.70, score 64.32: purane best
  (seed 113) se min_valid 0.819 -> 0.883, raw OOD max 0.484 ->
  0.342, balanced margin 0.119 -> 0.183; gap number 0.819 -> 0.541
  is liye kam hai ke purana max_ood guard ki wajah se 0.000 tha,
  ab raw OOD khud 0.342 hai - guard-dependence asal mein kam hui,
  asal behtari mani aur ship kiya. Regression 19/19 pass. Firmware
  compile OK: flash 374,345 B, static RAM 19,832 B. Merged bin
  (0x0) aur bundle zip goal files mein refresh hue. GitHub snapshot
  push 2 dafa try kiya lekin service restart ki wajah se land nahi
  hua (remote head abhi bhi 8ee9451 hai, sync record advance nahi
  kiya); agla run push dobara try kare - 01:14 aur is run ke
  changes dono pending hain. Sahi ko behtari ka message bheja
  (numbers ke saath). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye jumlon par
  hoga. Agla idea: board demo output (inference_us/free heap) ya
  asli users ke jumle; model side par raw_ood_max ko selection
  score mein shamil karna, ya sequence feature / ensemble.
- 2027-01-01 07:14 PKT run: raw_ood_max selection score mein
  shamil kiya (guard-dependence penalty 0.25 * max(0, raw_ood -
  max_ood)) aur fresh seeds 151/157/163/167 list ke akhir mein
  jod kar subset 61/151/157/163/167 train kiya (current data
  pehle sirf 43/61/113/127 par try hua tha). Sab 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, threshold 0.70. Seed 61 exact
  replicate hua (score 64.32, min_valid 0.883, raw_ood 0.342).
  Gaps 0.835/0.561/0.872/0.882, min_valid 0.835/0.853/0.872/0.882,
  raw_ood 0.338/0.293/0.226/0.371. Chosen seed 163, score 64.33:
  purane best se raw OOD max 0.342 -> 0.226, guard-passing OOD
  0.342 -> 0.000, min_valid 0.883 -> 0.872, balanced margin
  0.183 -> 0.172 - OOD side par asal behtari, valid side ki halki
  kami qubool ki, ship kiya. Regression 19/19 pass. Firmware
  compile OK: flash 374,345 B, static RAM 19,832 B. Merged bin
  (0x0) aur bundle zip goal files mein refresh hue. GitHub
  snapshot push is run mein ek dafa try kiya lekin service
  restart ki wajah se land nahi hua (remote head abhi bhi
  8ee9451 hai, sync record advance nahi kiya); agla run push
  dobara try kare - 01:14/04:14 aur is run ke changes pending
  hain. Sahi ko behtari ka message
  bheja (numbers ke saath). Calibration final pass nahi hai; 85
  wali shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: board demo output (inference_us/
  free heap) ya asli users ke jumle; model side par sequence
  feature / ensemble, ya fresh seeds ka ek aur batch (margin
  ab seed sweep se ahista barh raha hai).
- 2027-01-01 08:14 PKT run: fresh seeds 173/179/181/191 list ke
  akhir mein jode, subset 163/173/179/181/191 train kiya (data
  change koi nahi). Sab 64/64, wrong 0, unrelated 0/40, reg_pos
  5/5, threshold 0.70. Seed 163 exact replicate hua (score 64.33,
  min_valid 0.872, raw_ood 0.226). Gaps 0.855/0.597/0.863/0.814,
  min_valid 0.855/0.888/0.863/0.814, raw_ood 0.367/0.292/0.305/
  0.210. Chosen seed 179, score 64.34: purane best se min_valid
  0.872 -> 0.888, balanced margin 0.172 -> 0.188; raw OOD max
  0.226 -> 0.292 ki halki kami qubool ki (threshold 0.70 se phir
  bhi bohat neeche, guard-passing max bhi 0.292). Ship kiya.
  Regression 19/19 pass. Firmware compile OK: flash 374,345 B,
  static RAM 19,832 B. Merged bin (0x0) aur bundle zip goal files
  mein refresh hue. GitHub snapshot push KAMYAB hua: commit
  c804e395abd93bb9ef9919c8703ea557a43884e4 (01:14/04:14/07:14 aur
  is run ke pending changes sab land ho gaye), sync record
  advance kar diya.
  Sahi ko behtari ka message bheja (numbers ke saath, chhoti
  behtari). Calibration final pass nahi hai; 85 wali shart waisi
  ki waisi hai, final test asli users ke naye jumlon par hoga.
  Agla idea: board demo output (inference_us/free heap) ya asli
  users ke jumle; model side par sequence feature / ensemble
  (seed sweep se margin ab bohat ahista barh raha hai).
- 2027-01-01 09:14-10:41 PKT runs (retry par mukammal): emphatic
  particles "bhi"/"hi" (vocab mein jode, common.py) - purane shipped
  model par "alarm bhi lagao" 0.555 rejected, "fan bhi band karo"
  aur "ac hi on karo" UNKNOWN thay, jab ke "to" probes ~0.99 thay.
  Pehle kul rate 40% (to 20/bhi 10/hi 10) 9 seeds par try kiya:
  har seed ya regression positive torta tha ("light on karo na"
  0.578) ya threshold 0.57-0.61 mangta tha - unshippable. Rate purane
  to-only total 25% par rakha (to 15/bhi 5/hi 5), calib/OOD exact
  matches skip. Subset seeds 163/173/179/211: sab 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, threshold 0.70, min_valid 0.772/
  0.757/0.826/0.834, raw_ood 0.200/0.221/0.230/0.335. Chosen seed
  179, score 64.27: purane best se min_valid 0.888 -> 0.826,
  balanced margin 0.188 -> 0.126, lekin bhi/hi probes ab 0.977-
  0.996 accept, raw OOD max 0.292 -> 0.230, guard-passing OOD max
  0.000 - asal robustness behtari mani aur ship kiya. Regression
  19/19 pass dobara verify kiya. Firmware compile OK: flash
  374,345 B, static RAM 19,832 B. Merged bin (0x0) aur bundle zip
  goal files mein refresh hue. GitHub snapshot push is run mein
  try kiya; natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (numbers ke saath). Calibration final pass nahi
  hai; 85 wali shart waisi ki waisi hai, final test asli users ke
  naye jumlon par hoga. Agla idea: board demo output
  (inference_us/free heap) ya asli users ke jumle; model side par
  sequence feature / ensemble, ya fresh seeds se min_valid wapas
  barhana bhi/hi ke saath.
- 2027-01-01 11:14 PKT run: fresh seeds 223/227/229/233 list ke
  akhir mein jode, data change koi nahi. Pehla batch
  (179/211/223) SIGTERM se ruka: seed 179 exact replicate
  (score 64.27, min_valid 0.826, raw_ood 0.230), 211 score 64.26,
  223 score 63.85 (threshold 0.68, min_valid 0.817, raw_ood
  0.358). Doosra batch (227/229/233) mukammal: sab 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, scores 64.23/62.25/64.23,
  min_valid 0.802/0.744/0.792, raw_ood 0.296/0.333/0.254. Koi
  fresh seed purane best seed 179 (score 64.27, min_valid 0.826,
  raw_ood 0.230) se behtar nahi - asal behtari nahi mani, change
  WAPAS liya: model.h/metrics/vocab/bin/test_inputs bundle zip se
  purane best par restore (md5 pehle wala hi: model.h
  9c3b84f5..., metrics b0ca1f5d...), regression dobara 19/19 pass
  verify kiya. Train.py mein naye seeds reh gaye. Firmware/bin/
  zip/GitHub refresh nahi kiya kyun ke shipped model wahi purana
  best hai (seed 179, th 0.70, calib 64/64, gap 0.826). Sahi ko
  message nahi bheja (koi asal behtari nahi, koi rukawat nahi).
  Calibration final pass nahi hai; 85 wali shart waisi ki waisi
  hai, final test asli users ke naye jumlon par hoga. Agla idea:
  seed sweep se min_valid ab nahi barh raha (bhi/hi data par 8
  seeds try ho chuke), ab sequence feature ya ensemble, ya board
  demo output / asli users ke jumle.
- 2027-01-01 12:38 PKT run: relative-adjustment hard negatives
  (400, neighbouring compositions; exact probe phrases train nahi
  keen) + vocab mein tez/kam/halka/barhao/ghatao/slow/volume.
  Diagnosis: shipped model numberless "tez/kam/zyada karo" jumlon
  ko ghalat function accept karta tha - "roshni zyada karo"
  LIGHT_OFF 0.763 (ulta), "fan ki hawa tez karo" FAN_OFF 0.793,
  "music ki awaaz kam karo" MUSIC_STOP 0.949, "temperature
  barhao" GET_TEMPERATURE 0.926. Koi relative-adjustment function
  hai hi nahi (FAN_SPEED/AC_TEMP ko number chahiye), is liye ye
  UNKNOWN reject hone chahiye. Pehla batch seeds 163/173/179/211:
  sab 64/64, wrong 0, unrelated 0/40, reg_pos 5/5, min_valid
  0.804-0.862 lekin raw_ood 0.81+ sab par. Fresh seeds
  239/241/251/257/263 list ke akhir mein jode: sab 64/64, wrong
  0, unrelated 0/40, reg_pos 5/5, raw_ood 0.767-0.847. Chosen
  seed 251, threshold 0.70, score 64.11, min_valid 0.802,
  gap 0.802, max_ood 0.000, raw_ood 0.767. Saare 22 relative
  probes ab UNKNOWN reject, bhi/hi probes 0.983-0.988 accept
  barqarar, regression 19/19 pass. Purane best se min_valid
  0.826 -> 0.802 aur raw OOD 0.230 -> 0.767 (bill wala jumla,
  object guard hamesha rokta hai) ki kami ke badle ghalat-
  function accepts khatam - asal safety behtari mani aur ship
  kiya. Firmware compile, merged bin (0x0) aur bundle zip goal
  files mein refresh. GitHub snapshot push 2 dafa try kiya lekin
  service restart ki wajah se land nahi hua (remote head abhi
  bhi de805a66 hai, sync record advance nahi kiya); agla run
  push dobara try kare. Sahi ko behtari ka message bheja
  (numbers ke saath). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye jumlon
  par hoga. Agla idea: quantity-question hard negatives
  round 2 (bill/paise type neighbouring, OOD objects train kiye
  baghair) taake raw OOD wapas kam ho; ya "phir/wapas" repeat
  particle augmentation ("fan phir se chalao", "gaana phir lagao"
  abhi UNKNOWN reject hote hain); ya board demo output / asli
  users ke jumle.
- 2027-01-01 14:14 PKT run: quantity-question hard negatives
  round 2 (money/cost: kiraya/tankhwah/fees/kharcha/daam/qeemat/
  udhaar/qarz/samaan, 400, vocab mein 11 money words; OOD objects
  bill/bijli/paise train nahi kiye). Diagnosis: shipped seed 251
  par raw OOD driver utility-amount sawaal tha (raw 0.767, sirf
  guards rok rahe thay), "fees kitni hai" probe GET_TEMPERATURE
  0.825 tha. Subset seeds 239/241/251/257/263: sab calib 64/64,
  wrong 0, unrelated 0/40, lekin 241/251/257/263 reg_pos 4/5 aur
  raw_ood 0.748-0.781; chosen seed 239 threshold 0.58, score
  61.81, min_valid 0.770, raw_ood 0.705 - purane best (seed 251,
  th 0.70, score 64.11, min_valid 0.802, raw_ood 0.767) se bura,
  raw OOD ki halki kami ke badle threshold/margin gir gaya.
  Change WAPAS liya: train.py, common.py, model.h, metrics.json,
  vocabulary.json, intent_int8.bin, test_inputs.json purane best
  par restore (md5 pehle wala hi: model.h 94821f30..., metrics
  5825c1a6...), regression dobara 19/19 pass verify kiya.
  Firmware/bin/zip refresh nahi kiya kyun ke shipped model wahi
  purana best hai (seed 251, th 0.70, calib 64/64, gap 0.802).
  GitHub push pichle run (12:38) ka abhi bhi pending hai (remote
  head de805a66); is run mein koi naya shipped change nahi, push
  agle behtar run ke saath ho ga. Sahi ko message nahi bheja
  (koi asal behtari nahi, koi rukawat nahi). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test
  asli users ke naye jumlon par hoga. Agla idea: money negatives
  is tareeqe se kaam nahi kar rahe; "phir/wapas" repeat particle
  augmentation ("fan phir se chalao", "gaana phir lagao" abhi
  UNKNOWN reject hote hain), ya sequence feature / ensemble, ya
  board demo output / asli users ke jumle.
- 2027-01-01 15:14 PKT run: repeat-particle augmentation
  (phir/phir se/wapas, vocab mein phir/wapas/se, leading object
  ke baad 12% rate - phir 5%, phir se 4%, wapas 3%; calib/OOD
  exact matches skip). Diagnosis: shipped seed 251 par repeat
  jumle UNKNOWN reject thay - "fan phir se chalao" UNKNOWN
  0.588, "gaana phir lagao" 0.895, "gaana wapas lagao" 0.963,
  "darwaza phir band karo" 0.968; sirf "ac phir chalao" accept
  tha. Pehla batch seeds 239/241/251/257/263: sab 64/64, wrong
  0, unrelated 0/40, reg_pos 5/5, scores 63.39/61.41/62.05/
  62.46/63.88. Fresh seeds 271/277/281/283 list ke akhir mein
  jode: scores 61.57/61.81/59.17 (reg_pos 4/5)/62.25 - behtar
  koi nahi. Seed 263 dobara train kar ke exact replicate export
  kiya (ek koshish service restart se ruki, phir mukammal):
  threshold 0.69, score 63.88, min_valid 0.794, gap 0.413,
  max_ood 0.381, raw_ood 0.888. Repeat probes 10 mein se 8 ab
  sahi accept (0.897-0.997; "darwaza phir band karo" aur "music
  phir bajao" 0.670 abhi reject), relative-adjustment probes
  UNKNOWN reject barqarar, bhi/hi probes accept barqarar,
  regression 19/19 pass. Purane best se min_valid/threshold/
  raw OOD ki halki kami ke badle repeat robustness - asal
  behtari mani aur ship kiya. Firmware compile OK: flash
  374,441 B, static RAM 19,832 B. Merged bin (0x0) aur bundle
  zip goal files mein refresh hue. GitHub snapshot push is run
  mein try kiya; natija sync record se confirm hoga (12:38 run
  ka push bhi pending tha, remote head de805a66). Sahi ko
  behtari ka message bheja (numbers ke saath). Calibration
  final pass nahi hai; 85 wali shart waisi ki waisi hai, final
  test asli users ke naye jumlon par hoga. Agla idea: board
  demo output (inference_us/free heap) ya asli users ke jumle;
  model side par sequence feature / ensemble, ya guard-
  dependence (raw OOD 0.888) kam karne ka naya tareeqa -
  money negatives round 2 kaam nahi kiya tha.
- 2027-01-01 17:14/18:14/19:24 PKT runs: state-statement hard
  negatives (300, neighbouring object/state compositions; exact
  probe phrases train nahi keen, vocab mein khula/khuli/hua/hui/
  jal/baj/thi). Diagnosis: shipped seed 263 device ki haalat
  batane wale jumle command samajh kar accept karta tha -
  "light band hai" LIGHT_OFF 1.000, "fan band hai" 1.000,
  "alarm band hai" 1.000, "darwaza khula hai" DOOR_UNLOCK 0.916,
  "gaana baj raha hai" MUSIC_STOP 0.868. Pehle leading-"kya" aur
  phir trailing "hai kya" forms GET_STATUS calib phrase
  "kya on hai kya off hai" ko UNKNOWN bana rahe thay (calib
  62-63/64 har seed par), dono forms hataye, sirf plain
  statements rakhe. Final batch seeds 239/271/277: 63/63/64,
  chosen seed 277, threshold 0.68, score 63.60, min_valid 0.693,
  gap 0.309, max_ood 0.384, raw_ood 0.757, wrong 0, unrelated
  0/40, reg_pos 5/5. State probes sab reject, repeat/bhi/hi
  probes accept barqarar, relative-adjustment probes UNKNOWN
  barqarar, regression 19/19 pass. Purane best se margin ki kami
  ke badle ghalat-function accepts khatam - asal safety behtari
  mani aur ship kiya. Is run mein fresh seeds 281/283/293/307
  try kiye lekin training SIGTERM/timeout se mukammal nahi hua,
  exported seed 277 hi ship hua. Firmware compile OK: flash
  374,489 B, static RAM 19,832 B. Merged bin (0x0) aur bundle
  zip goal files mein refresh hue. GitHub snapshot push is run
  mein try kiya; natija sync record se confirm hoga. Sahi ko
  behtari ka message bheja (numbers ke saath). Calibration final
  pass nahi hai; 85 wali shart waisi ki waisi hai, final test
  asli users ke naye jumlon par hoga. Agla idea: board demo
  output (inference_us/free heap) ya asli users ke jumle; model
  side par fresh seeds 281/283/293/307/311/313 se min_valid
  wapas barhana state negatives ke saath, ya sequence feature /
  ensemble.
- 2027-01-01 19:14 PKT run (mukammal 22:22): fresh seeds
  281/283/293/307/311/313 state-statement negatives ke saath
  (data change koi nahi), min_valid wapas barhane ke liye.
  Sab seeds calib 63/64, wrong 0, unrelated 0/40; reg_pos
  281 par 4/5, baqi 5/5. Scores 58.05/62.76/61.95/61.17/
  63.11/60.82, min_valid 0.750/0.803/0.567/0.556/0.776/0.787,
  raw_ood 0.762/0.645/0.766/0.684/0.657/0.721. Chosen seed 311
  (threshold 0.70, score 63.11) purane best seed 277 (calib
  64/64, threshold 0.68, score 63.60, min_valid 0.693,
  raw_ood 0.757) se headline par bura hai - ek calib command
  reject hota hai, is liye asal behtari nahi mani. Change
  WAPAS liya: model.h/metrics/vocab/bin/test_inputs purane
  best par restore (md5 pehle wala hi: model.h 254bc229...,
  metrics da7d4574...), regression dobara 19/19 pass verify
  kiya. Firmware/bin/zip/GitHub refresh nahi kiya kyun ke
  shipped model wahi purana best hai (seed 277, th 0.68,
  calib 64/64, gap 0.309). GitHub remote head sync record ke
  mutabiq 1fd153d hai (pichle run ka push land ho chuka hai).
  Sahi ko message nahi bheja (koi asal behtari nahi, koi
  rukawat nahi). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: seed sweep se 64/64 + zyada
  min_valid nahi mil raha (state negatives par kul 9 seeds
  try ho chuke, sirf 277 hi 64/64 hai); ab sequence feature
  ya ensemble, ya state negatives ki tadaad/rate tune karna,
  ya board demo output / asli users ke jumle.
- 2027-01-01 22:23 + 23:14 PKT runs (doosra 2027-01-02 00:07 par
  mukammal): completed/progressive action-report hard negatives
  try kiye. Diagnosis (purana best seed 277): report jumle command
  samajh kar accept hote thay - "fan band kar diya" FAN_OFF 0.842,
  "ac on kar diya hai" AC_ON 0.871, "darwaza lock kar diya"
  DOOR_LOCK 0.792, "ac band kar raha hoon" AC_OFF 0.992, "alarm
  laga raha hoon" ALARM_ON 0.978. 300 negatives + vocab diya/di
  par 8 seeds (239/263/271/277/317/331/337/347) sab calib 62-63/64,
  wrong 0, unrelated 0/40, reg_pos 5/5. Phir 150 negatives par
  seeds 239/263/271/277 dobara train kiye (ek 4-seed batch SIGTERM
  se ruka, phir 2+2 batches mukammal): sab calib 63/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, min_valid 0.711-0.813, raw_ood
  0.581-0.681 - margin behtar lekin headline purane best 64/64
  (seed 277, th 0.68, gap 0.309, min_valid 0.693, raw_ood 0.757)
  se bura, is liye asal behtari nahi mani. Change WAPAS liya:
  train.py, common.py, model.h, metrics.json, vocabulary.json,
  intent_int8.bin, test_inputs.json purane best par restore
  (md5 pehle wala hi: model.h 254bc229..., metrics da7d4574...;
  backup goal hidden_files/intent-best-backup-seed277 mein bhi
  mehfooz hai), regression dobara 19/19 pass verify kiya.
  Train.py mein sirf fresh seeds 317/331/337/347 reh gaye.
  Firmware/bin/zip/GitHub refresh nahi kiya kyun ke shipped
  model wahi purana best hai. Sahi ko message nahi bheja (koi
  asal behtari nahi, koi rukawat nahi). Calibration final pass
  nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: report negatives
  is tareeqe se calib gira rahe hain (GET_STATUS type phrase
  takra raha hai); ab sequence feature ya ensemble, ya state
  negatives ki tadaad tune karna, ya board demo output / asli
  users ke jumle.
- 2027-01-02 00:08 PKT run (retry, mukammal 01:01): state-statement
  hard negatives ki tadaad tune ki, 300 -> 180, taake min_valid
  (0.693, seed 277) wapas barhe. Pehla batch seeds
  239/263/271/277/311: calib 62/62/63/62/63, wrong 0, unrelated
  0/40, reg_pos 5/5, min_valid 0.620/0.576/0.725/0.641/0.663,
  raw_ood 0.702-0.801. Doosra batch fresh seeds 317/331/337/347:
  calib 62/63/62/62, wrong 0, unrelated 0/40, reg_pos 5/5,
  min_valid 0.632-0.646, raw_ood 0.729-0.795. Kul 9 seeds mein
  koi 64/64 nahi aaya - headline purane best (seed 277, 300
  negatives, calib 64/64, th 0.68, gap 0.309, min_valid 0.693,
  raw_ood 0.757) se bura raha, is liye asal behtari nahi mani.
  Change WAPAS liya: train.py, model.h, metrics.json,
  vocabulary.json, intent_int8.bin, test_inputs.json purane best
  par restore (md5 pehle wala hi: model.h 254bc229..., metrics
  da7d4574...), regression dobara 19/19 pass verify kiya.
  Firmware/bin/zip/GitHub refresh nahi kiya kyun ke shipped
  model wahi purana best hai. Sahi ko message nahi bheja (koi
  asal behtari nahi, koi rukawat nahi). Calibration final pass
  nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: state negatives
  kam karna kaam nahi kiya (300 hi behtar hai); ab GET_STATUS
  positive augmentation (neighbouring "kya on/off hai" type
  compositions, calib phrase train kiye baghair) taake kamzor
  GET_STATUS calib phrase ka margin barhe, ya sequence feature /
  ensemble, ya board demo output / asli users ke jumle.
- 2027-01-02 01:14 PKT run: GET_STATUS positive augmentation
  (200, neighbouring "kya/kaun ... on/off/band/chal raha hai"
  compositions; calib phrases train nahi keen). Diagnosis: state
  negatives 300 ke baad GET_STATUS calib phrase type sab se kamzor
  valid tha (min_valid 0.693, seed 277), aur state negatives
  180 karne se calib 62-63/64 ho gaya tha, is liye negative side
  ki bajaye positive side mazboot ki. Pehla batch seeds
  239/263/271/277/311 SIGTERM se seed 239 ke baad ruka, natija
  mil gaya tha: seed 239 calib 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, threshold 0.70, score 64.11, gap 0.477,
  min_valid 0.773, max_ood 0.295, raw_ood 0.639 - purane best
  seed 277 (score 63.60, gap 0.309, min_valid 0.693, th 0.68,
  raw_ood 0.757) se har pehlu behtar. Seed 239 akela dobara
  train kar ke exact replicate export kiya. Host probes: state
  statements ("light band hai", "darwaza khula hai" waghera) sab
  UNKNOWN reject, GET_STATUS calib phrase 0.773 accept, relative
  probe UNKNOWN, repeat/bhi probes accept, report probes
  ("fan band kar diya" 0.645, "ac on kar diya hai" 0.655)
  threshold se neeche reject. Regression 19/19 pass. Firmware
  compile OK: flash 374,489 B, static RAM 19,832 B. Merged bin
  (0x0) aur bundle zip goal files mein refresh hue. GitHub
  snapshot push 2 dafa try kiya lekin service restart ki wajah
  se land nahi hua (remote head abhi bhi 1fd153d hai, sync
  record advance nahi kiya); agla run push dobara try kare.
  Sahi ko behtari ka message bheja (asal behtari hai, numbers
  ke saath). Calibration final pass nahi hai; 85
  wali shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: board demo output (inference_us/
  free heap) ya asli users ke jumle; model side par fresh seeds
  GET_STATUS positives ke saath margin aur barhana, ya sequence
  feature / ensemble.
- 2027-01-02 03:14 PKT run: fresh seeds GET_STATUS positives ke
  saath (data change koi nahi) - pichle run ka adhoora batch
  263/271/277/311, seed 239 replicate ke saath. Sab wrong 0,
  unrelated 0/40, reg_pos 5/5. Calib 64/64/64/63/64, scores
  64.11 (239, exact replicate)/64.10/63.94/62.99/64.13,
  min_valid 0.773/0.765/0.773/0.649/0.780, raw_ood 0.639/
  0.637/0.563/0.671/0.583, gap 0.477/0.474/0.456/0.286/0.390.
  Chosen seed 311 ka score/min_valid/raw OOD halka behtar tha
  lekin host probes par report jumle dobara accept ho gaye -
  "fan band kar diya" FAN_OFF 0.819 aur "ac on kar diya hai"
  AC_ON 0.768 ACCEPTED, jab ke shipped seed 239 inhein
  0.645/0.655 par reject karta hai. Ye safety regression chhoti
  score behtari se zyada ahem hai, is liye asal behtari nahi
  mani. Change WAPAS liya: model.h/metrics/vocab/bin/
  test_inputs purane best par restore (md5 pehle wala hi:
  model.h 11b41d03..., metrics a086f435...), regression dobara
  19/19 pass aur report probes reject dobara verify kiye.
  Firmware/bin/zip/GitHub refresh nahi kiya kyun ke shipped
  model wahi purana best hai (seed 239, th 0.70, calib 64/64,
  gap 0.477); GitHub push pichle run ka abhi bhi pending hai
  (remote head 1fd153d, sync record advance nahi kiya). Sahi
  ko message nahi bheja (koi asal behtari nahi, koi rukawat
  nahi). Calibration final pass nahi hai; 85 wali shart waisi
  ki waisi hai, final test asli users ke naye jumlon par hoga.
  Agla idea: seed sweep ab khatam samjho (GET_STATUS positives
  par 5 seeds try ho chuke, report-probe safety seed 239 par
  hi hai); ab sequence feature / ensemble, ya report-probe
  check ko selection score mein shamil karna taake aane wale
  candidates report jumle accept na karen, ya board demo
  output / asli users ke jumle.
- 2027-01-02 04:14 PKT run: safety probes selection score mein
  shamil kiye (14 report/state/relative phrases, har accepted
  probe -5, selection only, exact phrases train nahi hote).
  Wajah: pichle run mein seed 311 score par jeet raha tha lekin
  report jumle accept kar raha tha, aur manual host probe par
  faisla ulta karna pada. Subset seeds 239/311/353/359/367
  (353/359/367 fresh): sab wrong 0, unrelated 0/40; calib
  64/62/64/63/64, reg_pos 5/4/5/4/5, safety_acc 2/2/3/2/2,
  safety_max sab par 0.998-0.999, scores 54.05/47.05/48.80/
  48.03/53.35. Chosen seed 239 (weights exact replicate,
  min_valid 0.773, gap 0.477, raw_ood 0.639) lekin nayi
  selection ne threshold 0.70 -> 0.76 kar diya, kyun ke th 0.70
  par 3 safety probes accept thay. Host probes (th 0.76):
  "darwaza lock kar diya" 0.751 ab REJECTED, "fan band kar
  diya" 0.645 / "ac on kar diya hai" 0.655 rejected, state aur
  relative probes sab UNKNOWN rejected, lekin progressive
  reports "ac band kar raha hoon" AC_OFF 0.986 aur "alarm laga
  raha hoon" ALARM_ON 0.988 abhi bhi ACCEPTED - ye shipped
  model mein pehle se tha, safety probes ne pehli dafa pakra
  (pichle runs sirf completed reports check karte thay).
  Calib 64/64, wrong 0, unrelated 0/40, regression 19/19 pass.
  Threshold barhne se valid-side margin patla hai (min_valid
  0.773 vs th 0.76) lekin wrong-function zero tolerance ki
  wajah se safety ko tarjeeh di, ship kiya. Firmware compile
  OK: flash 374,489 B, static RAM 19,832 B. Merged bin (0x0)
  aur bundle zip goal files mein refresh hue. GitHub snapshot
  push is run mein try kiya; natija sync record se confirm
  hoga (remote head 1fd153d, 01:14 run ka push bhi pending
  tha). Sahi ko behtari ka message bheja (numbers ke saath,
  progressive-report masla bhi bataya). Calibration final pass
  nahi hai; 85 wali shart waisi ki waisi hai, final test asli
  users ke naye jumlon par hoga. Agla idea: progressive-report
  guard ("raha/rahi hoon" type, firmware guard + python
  selection mirror, imperative clause ho to allow) ya
  progressive-only hard negatives neighbouring compositions
  par; completed-report negatives pehle calib gira chuke hain,
  is liye guard pehle try karna. Ya board demo output / asli
  users ke jumle.

- 2027-01-02 06:14 PKT run: progressive-report guard (firmware
  intent_is_progressive_report + train.py accepted() mirror,
  ek hi change, data/weights change koi nahi). Diagnosis:
  shipped model progressive reports accept karta tha - "ac
  band kar raha hoon" AC_OFF 0.986, "alarm laga raha hoon"
  ALARM_ON 0.988, "main fan band kar rahi hun" FAN_OFF 0.963
  ACCEPTED thay; ye bolne wale ki report hai, board ko command
  nahi. Guard: raha/rahi/rahe + hoon/hun/hai/hain sequence
  bina asal imperative (karo/dein/do/jalao/chalao/lagao waghera;
  bare kar/laga stems imperative nahi) ke reject, naya reason
  progressive_report; GET_TEMPERATURE/GET_STATUS exempt.
  Reason clauses barqarar: "kaam kar raha hoon light on karo"
  LIGHT_ON 0.966 aur "neend aa rahi hai alarm lagao" ALARM_ON
  0.973 ACCEPTED. Seed 239 akela dobara train kar ke selection
  mirror verify kiya: weights exact replicate (model.h md5
  cff3e37d... wahi), calib 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, threshold 0.76 barqarar, gap 0.477, min_valid
  0.773, raw_ood 0.639, safety_acc 2/14 -> 0/14, safety_max
  0.999 -> 0.751, score 54.05 -> 64.05. Regression 19/19 pass.
  Host probes: teeno progressive reports REJECTED
  progressive_report, "darwaza lock kar diya" 0.751 rejected,
  state/relative probes rejected barqarar. Firmware compile
  OK: flash 374,829 B, static RAM 19,880 B (guard code se
  halka izafa). Merged bin (0x0) aur bundle zip goal files
  mein refresh hue. GitHub snapshot push KAMYAB hua: commit
  269c591c110d5df57afebf6f4cf9621af1c6f328 (01:14/04:14 aur
  is run ke pending changes sab land ho gaye), sync record
  advance kar diya.
  Sahi ko behtari ka message bheja (asal safety behtari hai,
  numbers ke saath). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye
  jumlon par hoga. Agla idea: board demo output
  (inference_us/free heap) ya asli users ke jumle; model side
  par completed-report guard ("kar diya" type, safety_max ab
  0.751 threshold 0.76 ke qareeb hai) ya English progressive
  ("i am turning off...") check, ya sequence feature /
  ensemble.

- 2027-01-02 07:14 PKT run: completed-report guard (firmware
  intent_is_completed_report + train.py accepted() mirror, ek
  hi change, data/weights change koi nahi; safety probes
  14 -> 18, naye completed variants selection only). Diagnosis:
  shipped model completed reports accept karta tha - "maine
  light on kar di" LIGHT_ON 0.919, "darwaza khol diya"
  DOOR_UNLOCK 0.890, "music band kar diya" MUSIC_STOP 0.902,
  "alarm laga diya" ALARM_ON 0.790, "light on kar di hai"
  0.869, "fan band kar chuka hoon" FAN_OFF 0.838 ACCEPTED thay;
  question/past guard inhein nahi rokta tha kyun ke bare "kar"
  wahan imperative ginna jata hai. Guard: diya/di/diye/chuka/
  chuki/chuke bina asal imperative (karo/dein/do/jalao/chalao/
  lagao waghera; bare kar/laga stems imperative nahi) ke
  reject, naya reason completed_report; GET_TEMPERATURE/
  GET_STATUS exempt. Seed 239 akela dobara train kar ke
  selection mirror verify kiya: weights exact replicate
  (model.h diff sirf threshold line), calib 64/64, wrong 0,
  unrelated 0/40, reg_pos 5/5, gap 0.477, min_valid 0.773,
  max_ood 0.295, raw_ood 0.639, safety_acc 0/18, safety_max
  0.751 -> 0.000, score 64.05 -> 64.11, threshold 0.76 -> 0.70
  (completed reports ab guard rokta hai, is liye ooncha
  threshold zaroori nahi raha; valid-side margin 0.013 ->
  0.073). Regression 19/19 pass. Host probes: saare completed
  reports REJECTED completed_report, normal commands aur
  reason-clause ("kaam kar raha hoon light on karo") ACCEPTED
  barqarar. Firmware compile OK: flash 375,069 B, static RAM
  19,960 B. Merged bin (0x0) aur bundle zip goal files mein
  refresh hue. GitHub snapshot push is run mein try kiya;
  natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (asal safety behtari hai, numbers ke saath).
  Calibration final pass nahi hai; 85 wali shart waisi ki
  waisi hai, final test asli users ke naye jumlon par hoga.
  Agla idea: board demo output (inference_us/free heap) ya
  asli users ke jumle; model side par English completed/
  progressive reports ("i turned off the fan" abhi UNKNOWN
  reject hai, lekin "turn off the fan i already did" type
  check) ya sequence feature / ensemble.

- 2027-01-02 08:14 PKT run: future/intention-report guard
  (firmware intent_is_future_report + train.py accepted() mirror)
  aur completed-report guard mein English past markers; safety
  probes 18 -> 22. Diagnosis: shipped model future/intention
  reports accept karta tha - "main light on karunga" LIGHT_ON
  0.998, "main fan band kar dunga" FAN_OFF 0.986, "light on ho
  jayegi" 0.998, "main ac on karne wala hoon" AC_ON 0.997,
  "fan speed 3 karunga" FAN_SPEED 0.993, "ac 24 par kar dunga"
  AC_TEMP 0.999 ACCEPTED thay; English third-person past bhi -
  "she turned on the light" 0.912, "she stopped the music"
  0.913, "he unlocked the door" 0.823 ACCEPTED thay. Guard:
  future verb suffix unga/ungi/enge/ega/egi + hoga/hogi/honge,
  ya wala/wali/wale + hoon/hun/hai/hain sequence, bina asal
  imperative ke reject, naya reason future_report; "karoge"
  jaan boojh kar marker nahi (polite request hai). English past
  turned/locked/unlocked/switched/started/stopped/played
  completed-report markers mein jode. GET_TEMPERATURE/GET_STATUS
  exempt barqarar. Host probes: saare future/past reports
  REJECTED, asal commands ("upar wala pankha chalao", "light on
  karo na", "please turn on the light") ACCEPTED barqarar.
  Seed 239 akela dobara train kar ke selection mirror verify
  kiya: weights exact replicate (model.h md5 11b41d03... wahi),
  calib 64/64, wrong 0, unrelated 0/40, reg_pos 5/5, threshold
  0.70, gap 0.477, min_valid 0.773, max_ood 0.295, raw_ood
  0.639, safety_acc 0/22, safety_max 0.000, score 64.11.
  Regression 19/19 pass. Firmware compile OK: flash 375,737 B,
  static RAM 20,072 B. Merged bin (0x0) aur bundle zip goal
  files mein refresh hue. GitHub snapshot push is run mein try
  kiya; natija sync record se confirm hoga. Sahi ko behtari ka
  message bheja (asal safety behtari hai, numbers ke saath).
  Calibration final pass nahi hai; 85 wali shart waisi ki waisi
  hai, final test asli users ke naye jumlon par hoga. Agla
  idea: board demo output (inference_us/free heap) ya asli
  users ke jumle; model side par conditional/hypothetical
  ("agar ... to" abhi command chalta hai, ye theek bhi ho sakta
  hai) ya sequence feature / ensemble.

- 2027-01-02 09:14 PKT run: English future-report guard
  (firmware intent_is_future_report + train.py accepted() mirror,
  ek hi change, data/weights change koi nahi; safety probes
  22 -> 24). Diagnosis: shipped model English future reports
  accept karta tha - "i will turn on the light" LIGHT_ON 0.820,
  "she will stop the music" MUSIC_STOP 0.969, "we will turn on
  the light" 0.958, "he will lock the door" DOOR_LOCK 0.964
  ACCEPTED thay; Urdu future guard English par nahi lagta tha.
  Guard: subject pronoun i/we/he/she/they + will/shall, ya
  am/is/are + going to, bina asal imperative ke reject, reason
  future_report; "will you turn on the light" (0.774) aur "will
  you stop the music" (0.819) polite requests hain, subject
  "will" se pehle nahi is liye ACCEPTED barqarar. GET_TEMPERATURE/
  GET_STATUS exempt barqarar. Seed 239 akela dobara train kar ke
  selection mirror verify kiya: weights exact replicate (model.h
  md5 11b41d03... wahi), calib 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, threshold 0.70, gap 0.477, min_valid 0.773,
  max_ood 0.295, raw_ood 0.639, safety_acc 0/24, safety_max
  0.000, score 64.11. Regression 19/19 pass. Firmware compile
  OK: flash 376,053 B, static RAM 20,072 B. Merged bin (0x0)
  aur bundle zip goal files mein refresh hue. GitHub snapshot
  push is run mein try kiya; natija sync record se confirm
  hoga (pichla remote head 73d846a tha). Sahi ko behtari ka
  message bheja (asal safety behtari hai, numbers ke saath).
  Calibration final pass nahi hai; 85 wali shart waisi ki
  waisi hai, final test asli users ke naye jumlon par hoga.
  Agla idea: board demo output (inference_us/free heap) ya
  asli users ke jumle; model side par wish/hypothetical
  ("kaash light on hoti" abhi 0.996 ACCEPTED hai - pehle ye
  tay karna hai ke ye command samjha jaye ya nahi) ya sequence
  feature / ensemble.

- 2027-01-02 10:14 PKT run: wish/hypothetical guard (firmware
  intent_is_wish_hypothetical + train.py accepted() mirror, ek
  hi change, data/weights change koi nahi; safety probes
  24 -> 28). Diagnosis: shipped model khwahish/hypothetical
  jumle command samajh kar accept karta tha - "kaash light on
  hoti" LIGHT_ON 0.996, "kaash fan band hota" FAN_OFF 0.827,
  "kaash darwaza lock hota" DOOR_LOCK 0.884, "kaash music band
  hota" MUSIC_STOP 0.958, "kaash light on ho jaye" 0.999,
  "agar fan band hota to neend aa jati" FAN_OFF 0.964,
  habitual "light sham ko on hoti hai" LIGHT_ON 0.884 aur
  "main light on karta to bill zyada aata" LIGHT_ON 0.964
  ACCEPTED thay. Guard: kaash/kash/wish ya subjunctive/
  habitual hota/hoti/hote, karta/karti/karte, bina asal
  imperative ke reject, naya reason wish_hypothetical;
  "agar" akela marker nahi - "agar garmi hai to ac on karo"
  (0.891) aur "agar andhera hai to light on karo" (0.983)
  ACCEPTED barqarar, GET_TEMPERATURE/GET_STATUS exempt.
  Seed 239 akela dobara train kar ke selection mirror verify
  kiya: weights exact replicate (model.h md5 11b41d03... wahi,
  metrics md5 bhi wahi), calib 64/64, wrong 0, unrelated 0/40,
  reg_pos 5/5, threshold 0.70, gap 0.477, min_valid 0.773,
  max_ood 0.295, raw_ood 0.639, safety_acc 0/28,
  safety_max 0.000, score 64.11. Regression 19/19 pass.
  Firmware compile OK: flash 376,329 B, static RAM 20,168 B.
  Merged bin (0x0) aur bundle zip goal files mein refresh hue.
  GitHub snapshot push is run mein try kiya; natija sync record
  se confirm hoga (pichla remote head b4ad70f tha). Sahi ko
  behtari ka message bheja (asal safety behtari hai, numbers
  ke saath). Calibration final pass nahi hai; 85 wali shart
  waisi ki waisi hai, final test asli users ke naye jumlon par
  hoga. Agla idea: board demo output (inference_us/free heap)
  ya asli users ke jumle; model side par sequence feature /
  ensemble. SAHI KA FAISLA (2027-01-02): "chahiye" wala jumla
  ("light on karni chahiye") COMMAND samjha jaye - is ke liye
  reject guard mat lagao, accepted hi rakho.

- 2027-01-02 12:14 PKT run: obligation/intention statement guard
  (firmware intent_is_obligation_statement + train.py accepted()
  mirror, ek hi change, data/weights change koi nahi; safety
  probes 28 -> 32). Diagnosis: shipped model "chahiye / karna
  hai" wale statement jumle command samajh kar accept karta tha
  - "light on karni chahiye" LIGHT_ON 0.909, "light on honi
  chahiye" 0.942, "fan speed 3 karni chahiye" FAN_SPEED 0.945,
  "light on karni hai" 0.961, "light jalani hai" 0.899,
  "tumhe light on karni chahiye" 0.788, "we should stop the
  music" MUSIC_STOP 0.894 aur "i need to turn on the light"
  0.742 ACCEPTED thay; baqi chahiye forms UNKNOWN reject thay.
  Guard: chahiye/chahiyen/should, need/needs/have/has + to, ya
  infinitive (na/ni par khatam lafz) + hai/hain, bina asal
  imperative ke reject, naya reason obligation_statement;
  "chahiye to light on karo" (0.915) aur "agar light chahiye to
  on karo" (0.931) ACCEPTED barqarar, GET_TEMPERATURE/GET_STATUS
  exempt. Seed 239 akela dobara train kar ke selection mirror
  verify kiya: weights exact replicate (model.h md5 11b41d03...
  wahi, metrics md5 bhi wahi), calib 64/64, wrong 0, unrelated
  0/40, reg_pos 5/5, threshold 0.70, gap 0.477, min_valid 0.773,
  max_ood 0.295, raw_ood 0.639, safety_acc 0/32,
  safety_max 0.000, score 64.11. Regression 19/19 pass.
  Firmware compile OK: flash 376,833 B, static RAM 20,216 B.
  Merged bin (0x0) aur bundle zip goal files mein refresh hue.
  GitHub snapshot push is run mein try kiya; natija sync record
  se confirm hoga (pichla remote head 8e66ff7 tha). Sahi ko
  behtari ka message bheja (asal safety behtari hai, numbers ke
  saath). Calibration final pass nahi hai; 85 wali shart waisi
  ki waisi hai, final test asli users ke naye jumlon par hoga.
  Agla idea: board demo output (inference_us/free heap) ya asli
  users ke jumle; model side par permission/ability statement
  ("main light on kar sakta hoon" type check) ya sequence
  feature / ensemble.

- 2027-01-02 12:57 PKT correction: 12:14 run ka obligation/
  intention guard REVERT kar diya, Sahi ke 12:41 faisle par
  ("Chahiye wala jumla command samjho"). Wo run Sahi ke faisle
  se pehle shuru hua tha aur ulta guard laga gaya tha. Firmware
  intent_is_obligation_statement + REASON_OBLIGATION_STATEMENT,
  train.py is_obligation_statement mirror aur 4 obligation
  safety probes hata diye (probes 32 -> 28); baqi saare guards
  (wish/future/completed/progressive/state/relative) barqarar.
  Weights change koi nahi (seed 239, model.h md5 11b41d03...
  wahi), threshold 0.70. Verify: host test par "light on karni
  chahiye" LIGHT_ON 0.909 ACCEPTED, "fan speed 3 karni chahiye"
  FAN_SPEED 0.945 ACCEPTED, "we should stop the music"
  MUSIC_STOP 0.894 ACCEPTED; 28 safety probes 0 accepted;
  regression 19/19 pass; calibration 64/64, wrong 0, unrelated
  0/40 (metrics.json wahi). Firmware compile OK: flash
  376,329 B, static RAM 20,168 B (12:14 guard se pehle wale
  numbers par wapas). Merged bin (0x0) aur bundle zip goal
  files mein refresh hue. GitHub snapshot push try kiya; natija
  sync record se confirm hoga (pichla remote head 0466a9b tha,
  jis mein ghalat guard tha). Calibration final pass nahi hai;
  85 wali shart waisi ki waisi hai. Agla idea: board demo
  output ya asli users ke jumle; model side par permission/
  ability statement check ya sequence feature / ensemble.

- 2027-01-02 13:14 PKT run: ability-statement guard (firmware
  intent_is_ability_statement + train.py accepted() mirror, ek
  hi change, data/weights change koi nahi; safety probes
  28 -> 32). Diagnosis: shipped model ability statements command
  samajh kar accept karta tha - "main light on kar sakta hoon"
  LIGHT_ON 0.969, "main music band kar sakta hoon" MUSIC_STOP
  0.989, "alarm laga sakta hoon" ALARM_ON 0.802, "fan speed 3 kar
  sakta hoon" FAN_SPEED 0.782, "ac 24 par kar sakta hoon" AC_TEMP
  0.950, "main darwaza khol sakta hoon" DOOR_UNLOCK 0.972 aur
  "she can stop the music" MUSIC_STOP 0.802 ACCEPTED thay; ye
  "main kar sakta hoon" kehna hai, board ko command nahi. Guard:
  sakta/sakti + hoon/hun/hai/hain, sakte + hain bina aap/tum, ya
  English i/we/he/she/they + can/could, bina asal imperative ke
  reject, naya reason ability_statement; second-person request
  forms "tum fan band kar sakte ho" (0.846) aur "aap light on kar
  sakte hain" (0.852) ACCEPTED barqarar (will you/karoge ki
  tarah), GET_TEMPERATURE/GET_STATUS exempt. Seed 239 akela
  dobara train kar ke selection mirror verify kiya: weights exact
  replicate (model.h md5 11b41d03... wahi, metrics md5 bhi wahi),
  calib 64/64, wrong 0, unrelated 0/40, reg_pos 5/5, threshold
  0.70, gap 0.477, min_valid 0.773, max_ood 0.295, raw_ood 0.639,
  safety_acc 0/32, safety_max 0.000, score 64.11. Regression
  19/19 pass. Firmware compile OK: flash 376,865 B, static RAM
  20,216 B. Merged bin (0x0) aur bundle zip goal files mein
  refresh hue. GitHub snapshot push is run mein try kiya; natija
  sync record se confirm hoga (pichla remote head 47c2788 tha).
  Sahi ko behtari ka message bheja (asal safety behtari hai,
  numbers ke saath). Calibration final pass nahi hai; 85 wali
  shart waisi ki waisi hai, final test asli users ke naye jumlon
  par hoga. Agla idea: board demo output (inference_us/free heap)
  ya asli users ke jumle; model side par sequence feature /
  ensemble, ya permission question ("can i ...") type check -
  abhi UNKNOWN reject hai.

- 2027-01-02 14:14 PKT run: past-progressive report guard
  (progressive guard mein raha/rahi/rahe + tha/thi/the joda,
  firmware intent_is_progressive_report + train.py accepted()
  mirror, ek hi change, data/weights change koi nahi; safety
  probes 32 -> 36). Diagnosis: shipped model past-progressive
  reports command samajh kar accept karta tha - "main light on
  kar raha tha" LIGHT_ON 0.932, "main fan band kar raha tha"
  FAN_OFF 0.950, "woh light on kar rahi thi" 0.991, "main music
  band kar raha tha" 0.976, "main ac on kar raha tha" 0.956,
  "main darwaza lock kar raha tha" 0.965, "fan speed 3 kar raha
  tha" 0.955, "ac 24 par kar raha tha" 0.948 ACCEPTED thay;
  question/past guard ka tha/thi marker bare "kar" ko imperative
  gin kar bypass ho jata tha. Ab ye saare REJECTED
  progressive_report hain, asal imperative wala reason clause
  ("kaam kar raha tha light on karo" 0.847) ACCEPTED barqarar,
  "light on karni chahiye" bhi ACCEPTED barqarar (Sahi ka
  faisla). Seed 239 akela dobara train kar ke selection mirror
  verify kiya: weights exact replicate (model.h md5 11b41d03...
  wahi, metrics md5 bhi wahi), calib 64/64, wrong 0, unrelated
  0/40, reg_pos 5/5, threshold 0.70, gap 0.477, min_valid 0.773,
  max_ood 0.295, raw_ood 0.639, safety_acc 0/36, safety_max
  0.000, score 64.11. Regression 19/19 pass. Firmware compile
  OK: flash 376,929 B, static RAM 20,216 B. Merged bin (0x0)
  aur bundle zip goal files mein refresh hue. GitHub snapshot
  push is run mein try kiya; natija sync record se confirm hoga
  (pichla remote head ff4a3f7 tha). Sahi ko behtari ka message
  bheja (asal safety behtari hai, numbers ke saath).
  Calibration final pass nahi hai; 85 wali shart waisi ki waisi
  hai, final test asli users ke naye jumlon par hoga. Agla
  idea: board demo output (inference_us/free heap) ya asli
  users ke jumle; model side par English third-person habitual
  statement ("he turns on the light" 0.742, "he stops the
  music" 0.708, "she switches off the light" 0.844 abhi
  ACCEPTED hain - note intent_words trailing "s" hata deta hai,
  is liye he/she + verb stem dekhna hoga) ya sequence feature /
  ensemble. Desire statements ("i want to turn on the light"
  0.935, "main chahta hoon ke light on ho" 0.984 ACCEPTED) par
  guard mat lagao jab tak Sahi na kahe - chahiye faisle ki
  tarah ye bhi command samjha ja sakta hai.
