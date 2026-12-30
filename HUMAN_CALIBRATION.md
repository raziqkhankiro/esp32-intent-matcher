# Asli logon ke jumlon se calibration set

Masla: purana calibration set (64 jumle) maine khud likha tha,
training jaisi zabaan mein, is liye 63/64 chal gaye jabke blind test
mein 76/100 chale. Threshold asli zabaan par parakha hi nahi gaya.

Hal: calibration jumle asli log likhen, apne andaz mein, baghair
training ya purane test jumle dekhe. Ye kit usi ke liye hai. Jab
jumle aa jayenge to threshold unhi par dobara chuna jayega, aur 85
wali shart waisi ki waisi rahegi. Agla 200 wala test bhi asli logon
ke jumlon par hoga, AI ke likhe par nahi.

## Logon ko kya kehna hai (ye hissa un ko bhej do)

> Main ek chhota sa device bana raha hoon jo likhi hui command samajh
> kar light, pankha, AC, alarm aur music chalata hai. Mujhe tumhari
> madad chahiye: neeche walay kaamon ke liye command apne alfaaz mein
> likho, jaise tum ghar mein kisi ko kehte. Roman Urdu ya English,
> jaise marzi. Ghalat spelling ki fikar mat karo, jaise aam tor par
> type karte ho waisa likho. Ek kaam ke liye ek jumla.
>
> 1. Light jalana
> 2. Light band karna
> 3. Pankha chalana
> 4. Pankha band karna
> 5. Pankhe ki speed kisi number par karna (1 se 5)
> 6. AC chalana
> 7. AC band karna
> 8. AC ka temperature kisi number par karna (16 se 30)
> 9. Kamre ka temperature poochna
> 10. Saari cheezon ki halat/status poochna
> 11. Darwaze ko tala lagana
> 12. Darwaze ka tala kholna
> 13. Alarm lagana
> 14. Alarm band karna
> 15. Gaana/music chalana
> 16. Gaana/music band karna
> 17. Kisi cheez ko mana karna, jaise "ye mat karo" apne andaz mein
> 18. Koi aisi baat jo device se taluq hi nahi rakhti

Zaroori: un ko koi misaal wala jumla mat do, warna sab waisa hi
likhenge aur set phir aasaan ho jayega. Har banda apne andaz mein
likhe, yahi asal qeemat hai.

## Kitne jumle chahiye

- Kam az kam 5 log, har ek upar walay 18 kaam ek ek dafa likhe:
  90 jumle. 8-10 log hon to behtar, 144-180 jumle.
- In mein se aadhe calibration ke liye (threshold chunne ke liye),
  aadhe alag rakh kar aakhri test ke liye, taake test walay jumle
  threshold chunne mein istemal na hon.
- Board ke log (`log` command) se bhi asli jumle milenge: jo command
  tum ya ghar walay asal mein type karoge aur reject hogi, wo sab se
  qeemti data hai.

## Jumle kahan likhne hain

`human_calibration_template.csv` mein har jumla ek line: pehle
column mein jumla, dusre mein kaam ka number (1-18), teesre mein
likhne walay ka naam ya number. Phir ye file mujhe bhej do.

Main phir: overlap check karunga (training se milta jumla calibration
se bahar), threshold asli jumlon par dobara chununga, aur natija
teen counts mein dunga. Code ya threshold badla to aakhri test naye
asli jumlon par hoga, purane par nahi.
