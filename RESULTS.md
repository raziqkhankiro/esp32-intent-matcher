# Test natije: saat blind tests, koi pass nahi

Shartein har test se pehle freeze huin (file hashes ke saath,
`tests/PASS_CRITERIA*.md`): ghalat function **0/200**, sahi function
kam az kam **85/100**, sahi rejection kam az kam **90/100**, INT8
accuracy float32 se 1 point ke andar. **85 wali shart kam nahi hogi,
aur agla test AI ke likhe jumlon par nahi hoga** (Sahi ka faisla,
2026-12-30).

Har test: 100 sahi command (takreeban 8 akhir mein polite "na" walay),
30 ulte (mat/nahi/nai/nhi/mt/dont/pehle "na"), 30 be-taluq, 20
do-command, 20 number walay maslay. Jumle ek alag AI agent ne likhe
jis ne training data nahi dekha tha - ye asli insaan wala blind test
nahi hai. Training/calibration/pichle test se exact milta jumla score
se pehle badal diya gaya.

| version | sahi | sahi reject hui | GHALAT function | must-reject sahi | keyword baseline ghalat | verdict |
|---|---|---|---|---|---|---|
| v1 | 70 | 30 | 2 | 98 | 63 | FAIL |
| v2 | 76 | 19 | 6 | 99 | 64 | FAIL |
| v3 | 88 | 12 | 2 | 98 | 61 | FAIL |
| v4 | 82 | 18 | 0 | 100 | 62 | FAIL (sahi 85 se kam) |
| v5 | 87 | 13 | 1 | 99 | 63 | FAIL |
| v6 | 86 | 14 | 1 | 99 | 59 | FAIL |
| v7 | 76 | 24 | 0 | 100 | 56 | FAIL (sahi 85 se kam) |

## Saare test jumle kahan hain

- `tests/test200_v1_burned.json` ... `test200_v6_burned.json`,
  `tests/test200.json` (v7): har jumla, category aur expected natija.
- `tests/test_results_v7.csv`: v7 ke har jumle ka asal natija
  (predicted intent, confidence, accepted/rejected, wajah, verdict).
  Ye maujooda model+guards ko host par chala kar banaya gaya hai, wahi
  code jo firmware mein hai.
- v1-v6 ke har jumle ke natije alag se save nahi hue thay, sirf upar
  walay majmooi counts aur ghalat jumle report hue thay. Purana model
  har version par badal gaya, is liye wo natije dobara banana mumkin
  nahi - jo hai wahi likha hai, andaza nahi lagaya.

## Calibration wala masla (Sahi ki nishandahi, durust hai)

Calibration par 63/64 chale, blind test mein 76/100. Yani calibration
jumle bohat aasaan thay: wo bhi maine hi likhe thay, training jaisi
zabaan mein. Is liye threshold 0.72 asli logon ki zabaan par parakha
hua nahi hai. Naya calibration set asli logon ke jumlon se banega,
dekho `HUMAN_CALIBRATION.md`.

## V7 ke baad firmware mein tabdeeli (model/guards wohi)

Sahi ke kehne par sirf do cheezein jodi gayin, intent faisla karne
wala code nahi badla, aur koi V8 test nahi chalaya gaya:

1. Board har jumla aur natija `/log.csv` mein log karta hai
   (`log` command se dekho, `log clear` se saaf karo).
2. Tala kholna do-step hai: accepted unlock ke baad 10 second mein
   `confirm` type karna hoga. Pin sirf LED hai, asli lock nahi judega.

Size ab: flash 365,765 bytes, static RAM 19,920 bytes (LittleFS
shamil). Board ki asal speed/heap abhi nahi napi gayi, board par
`demo` chalne ke baad pata chalegi.

## V7 ke baad bug fixes (2026-12-30, Sahi ki report par)

Ye blind test nahi hai, sirf regression hai (`tests/regression_bugs.py`,
19/19 pass). Shartein waisi hi hain: sahi >= 85, ghalat = 0, asli
users ke jumlon par.

1. Sawal/past tense action nahi chalata: "darwaza kab unlock hua" aur
   "light off karna bhool gaya" ab `question_past` wajah se reject.
   Wajah walay jumle phir bhi chalte hain: "main jag gaya hoon, alarm
   band karo". Temperature/status poochna exempt hai.
2. Minus aur decimal reject: "fan speed -3" aur "ac 24.5" ab
   `invalid_number`, chup chaap 3 ya 24 nahi bante.
3. `intent_number()` mein 3 digit ki limit, lambi digit run overflow
   ki bajaye out-of-range reject hoti hai.
4. `platformio.ini` mein native USB CDC on boot, port ki tafseel
   `FLASH_STEPS.md` mein.
5. Merged .bin: connector sirf text files upload karta hai, binary
   repo/Releases mein us rasta se nahi ja sakti. .bin chat mein aur
   bundle zip mein milti hai; repo se source build karke bhi ban jati hai.
6. Test jumle asli users se: kit tayyar hai (`HUMAN_CALIBRATION.md`),
   jumle aana baqi hain. Bug regression tests jod diye gaye hain.
7. Board par inference_us/free heap: abhi nahi napa gaya, board Sahi
   ke paas hai. `demo` ka output aane par yahan asal number likha
   jayega, andaza nahi.
